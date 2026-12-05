"""End-to-end FFmpeg media pipeline test using synthetic 16:9 test media."""

import subprocess
from pathlib import Path

from app.models import RenderClipRequest
from app.services.downloader import probe_video
from app.services.video_pipeline import _run_clip_pipeline_sync, resolve_plan_permissions


def test_plan_permissions_enforce_locks():
    plan_free, q_free, s_free = resolve_plan_permissions("free", "4k60", "hormozi_bounce")
    assert plan_free["watermark"] is True
    assert q_free == "1080p"
    assert s_free == "classic_clean"

    plan_pro, q_pro, s_pro = resolve_plan_permissions("pro_299", "4k60", "hormozi_bounce")
    assert plan_pro["watermark"] is False
    assert q_pro == "4k"
    assert s_pro == "hormozi_bounce"

    plan_studio, q_studio, s_studio = resolve_plan_permissions("studio_1200", "4k60", "glitch_cyber")
    assert plan_studio["watermark"] is False
    assert q_studio == "4k60"
    assert s_studio == "glitch_cyber"


def test_synthetic_ffmpeg_render_pipeline(tmp_path: Path):
    src_video = tmp_path / "synthetic_16_9.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f", "lavfi", "-i", "testsrc=duration=3:size=1280x720:rate=30",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=3:sample_rate=48000",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            str(src_video),
        ],
        capture_output=True,
        check=True,
    )

    req = RenderClipRequest(
        sourceId="synthetic",
        startTime=0.0,
        endTime=2.5,
        enableReframe=True,
        enableAudioEnhance=True,
        enableCaptions=False,
        captionStyle="classic_clean",
        plan="free",
        quality="1080p",
    )
    res = _run_clip_pipeline_sync(src_video, req)
    assert res.width == 1080
    assert res.height == 1920
    assert res.watermarkApplied is True
    assert res.audioEnhanced is True

    out_name = res.downloadUrl.rsplit("/", 1)[-1]
    from app.config import settings
    out_file = settings.EXPORT_DIR / out_name
    assert out_file.is_file()
    out_meta = probe_video(out_file)
    assert out_meta.width == 1080
    assert out_meta.height == 1920
    out_file.unlink(missing_ok=True)
