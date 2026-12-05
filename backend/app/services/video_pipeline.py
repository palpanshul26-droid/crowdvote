"""Low-memory (<1GB RAM) sequential AI video clipping pipeline."""

from __future__ import annotations

import asyncio
import gc
import shutil
import subprocess
import uuid
from pathlib import Path

from app.config import CAPTION_STYLES, PLANS, QUALITY_PRESETS, settings
from app.models import RenderClipRequest, RenderClipResponse
from app.services.audio_service import enhance_audio_track
from app.services.caption_service import (
    build_ass_subtitles,
    flatten_words,
    transcribe_with_word_timestamps,
)
from app.services.downloader import probe_video
from app.services.reframe_service import analyze_face_tracking, write_sendcmd_script

# Process strictly one clip at a time to stay under 1GB RAM on free-tier CPU hosts.
_PIPELINE_LOCK = asyncio.Semaphore(1)


def resolve_plan_permissions(plan_id: str, requested_quality: str, requested_style: str) -> tuple[dict, str, str]:
    """Enforce server-side subscription limits on quality, caption style, and watermark."""
    plan = PLANS.get(plan_id, PLANS["free"])

    # Enforce quality cap
    quality_order = ["1080p", "4k", "4k60"]
    max_q = plan["maxQuality"]
    req_idx = quality_order.index(requested_quality) if requested_quality in quality_order else 0
    max_idx = quality_order.index(max_q)
    effective_quality = quality_order[min(req_idx, max_idx)]

    # Enforce caption style tier
    style_meta = CAPTION_STYLES.get(requested_style, CAPTION_STYLES["classic_clean"])
    if style_meta["tier"] not in plan["allowedTiers"]:
        effective_style = "classic_clean"
    else:
        effective_style = style_meta["id"]

    return plan, effective_quality, effective_style


def _build_watermark_filter(width: int) -> str:
    """Subtle translucent watermark for Free tier exports."""
    font_size = max(24, int(width * 0.028))
    return (
        f"drawtext=text='VyralClipper Free':fontsize={font_size}:"
        "fontcolor=white@0.42:x=w-tw-36:y=48:"
        "shadowcolor=black@0.35:shadowx=2:shadowy=2"
    )


def _run_clip_pipeline_sync(source_path: Path, req: RenderClipRequest) -> RenderClipResponse:
    clip_id = uuid.uuid4().hex[:12]
    job_dir = settings.WORK_DIR / f"job_{clip_id}"
    job_dir.mkdir(parents=True, exist_ok=True)
    output_mp4 = settings.EXPORT_DIR / f"vyral_{clip_id}.mp4"

    try:
        meta = probe_video(source_path)
        start = max(0.0, min(req.startTime, max(0.0, meta.duration - 1.0)))
        end = min(meta.duration, max(start + 1.0, req.endTime))
        clip_duration = round(end - start, 2)

        plan, effective_quality, effective_style = resolve_plan_permissions(
            req.plan, req.quality, req.captionStyle
        )
        preset = QUALITY_PRESETS[effective_quality]
        out_w, out_h, out_fps, crf = preset["width"], preset["height"], preset["fps"], preset["crf"]

        # 1. Trim exact segment with reset timestamps (0.0s base)
        segment_mp4 = job_dir / "segment.mp4"
        trim_cmd = [
            "ffmpeg",
            "-y",
            "-ss", f"{start:.3f}",
            "-t", f"{clip_duration:.3f}",
            "-i", str(source_path),
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "19",
            "-pix_fmt", "yuv420p",
        ]
        if meta.has_audio:
            trim_cmd.extend(["-c:a", "aac", "-b:a", "192k", "-ar", "48000"])
        else:
            trim_cmd.append("-an")
        trim_cmd.append(str(segment_mp4))
        subprocess.run(trim_cmd, capture_output=True, check=True)

        seg_meta = probe_video(segment_mp4)

        # 2. Build video filter chain (AI Reframe 9:16 + AI Captions + Watermark)
        vf_parts: list[str] = []
        if req.enableReframe:
            reframe_plan = analyze_face_tracking(
                segment_mp4,
                src_w=seg_meta.width,
                src_h=seg_meta.height,
                fps=seg_meta.fps,
            )
            cmd_file = write_sendcmd_script(reframe_plan, job_dir / "crop_cmds.txt")
            if cmd_file is not None:
                vf_parts.append("sendcmd=f=crop_cmds.txt")
            vf_parts.append(
                f"crop=w={reframe_plan.crop_w}:h={reframe_plan.crop_h}:x={reframe_plan.default_x}:y={reframe_plan.default_y}"
            )
            vf_parts.append(f"scale={out_w}:{out_h}:flags=lanczos")
        else:
            # Pillarboxed / fit 9:16 canvas with soft blurred background or scale+pad
            vf_parts.append(
                f"scale={out_w}:{out_h}:force_original_aspect_ratio=decrease,"
                f"pad={out_w}:{out_h}:(ow-iw)/2:(oh-ih)/2:color=#0F172A"
            )

        # 3. AI Captions (Faster-Whisper word timestamps -> .ass)
        word_count = 0
        if req.enableCaptions and seg_meta.has_audio:
            segments = transcribe_with_word_timestamps(segment_mp4, job_dir)
            words = flatten_words(segments)
            word_count = len(words)
            if words:
                ass_content = build_ass_subtitles(
                    words,
                    style_id=effective_style,
                    play_res_x=out_w,
                    play_res_y=out_h,
                )
                (job_dir / "subs.ass").write_text(ass_content, encoding="utf-8")
                vf_parts.append("ass=subs.ass")

        # 4. Watermark on Free tier
        if plan["watermark"]:
            vf_parts.append(_build_watermark_filter(out_w))

        # 5. AI Audio Enhance (48kHz WAV -> DeepFilterNet/RNNoise/afftdn -> -14 LUFS)
        audio_input_path: Path | None = None
        if req.enableAudioEnhance and seg_meta.has_audio:
            enhanced_wav = job_dir / "enhanced.wav"
            enhance_audio_track(
                segment_mp4,
                enhanced_wav,
                work_dir=job_dir,
                mode=plan["audioMode"],
            )
            audio_input_path = enhanced_wav

        # 6. Final streaming FFmpeg render pass
        render_cmd = ["ffmpeg", "-y", "-i", "segment.mp4"]
        if audio_input_path is not None:
            render_cmd.extend(["-i", "enhanced.wav"])

        render_cmd.extend([
            "-vf", ",".join(vf_parts),
            "-r", str(out_fps),
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", crf,
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
        ])

        if audio_input_path is not None:
            render_cmd.extend(["-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest"])
        elif seg_meta.has_audio:
            render_cmd.extend(["-map", "0:v:0", "-map", "0:a:0", "-c:a", "aac", "-b:a", "160k"])
        else:
            render_cmd.append("-an")

        render_cmd.append(str(output_mp4))
        subprocess.run(render_cmd, cwd=str(job_dir), capture_output=True, check=True)

        return RenderClipResponse(
            clipId=clip_id,
            downloadUrl=f"/api/clips/{output_mp4.name}",
            duration=clip_duration,
            width=out_w,
            height=out_h,
            fps=out_fps,
            watermarkApplied=bool(plan["watermark"]),
            captionStyle=effective_style,
            audioEnhanced=bool(req.enableAudioEnhance and seg_meta.has_audio),
            reframed=req.enableReframe,
            wordCount=word_count,
        )
    finally:
        # Delete temporary working files immediately after export to conserve disk & RAM
        shutil.rmtree(job_dir, ignore_errors=True)
        gc.collect()


async def render_clip_sequential(source_path: Path, req: RenderClipRequest) -> RenderClipResponse:
    """Serialize heavy video renders under a 1-slot semaphore to prevent OOM."""
    async with _PIPELINE_LOCK:
        return await asyncio.to_thread(_run_clip_pipeline_sync, source_path, req)
