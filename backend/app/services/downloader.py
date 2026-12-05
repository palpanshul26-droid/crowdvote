"""Video ingestion, URL downloading (yt-dlp / direct HTTP), and FFprobe inspection."""

from __future__ import annotations

import asyncio
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
import httpx


@dataclass
class VideoMetadata:
    duration: float
    width: int
    height: int
    fps: float
    has_audio: bool


def probe_video(video_path: Path) -> VideoMetadata:
    """Inspect video dimensions, fps, duration, and audio presence using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    info = json.loads(res.stdout)

    video_stream = None
    has_audio = False
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video" and video_stream is None:
            video_stream = stream
        elif stream.get("codec_type") == "audio":
            has_audio = True

    if video_stream is None:
        raise ValueError("Uploaded file does not contain a valid video stream.")

    width = int(video_stream.get("width", 1920))
    height = int(video_stream.get("height", 1080))

    fps_raw = video_stream.get("r_frame_rate") or video_stream.get("avg_frame_rate") or "30/1"
    if "/" in fps_raw:
        num, den = fps_raw.split("/", 1)
        fps = float(num) / max(1.0, float(den))
    else:
        fps = float(fps_raw)
    if fps <= 0 or fps > 120:
        fps = 30.0

    duration_raw = (
        video_stream.get("duration")
        or info.get("format", {}).get("duration")
        or 0.0
    )
    duration = max(0.1, float(duration_raw))

    return VideoMetadata(
        duration=duration,
        width=width,
        height=height,
        fps=round(fps, 2),
        has_audio=has_audio,
    )


def _is_direct_video_url(url: str) -> bool:
    path = urlparse(url).path.lower()
    return any(path.endswith(ext) for ext in (".mp4", ".mov", ".webm", ".mkv", ".m4v"))


def _validate_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Please provide a valid http:// or https:// video URL.")
    return url.strip()


async def download_video_from_url(url: str, output_dir: Path, source_id: str) -> Path:
    """Download a video from a direct URL or YouTube/social link using yt-dlp."""
    clean_url = _validate_url(url)
    output_dir.mkdir(parents=True, exist_ok=True)
    target_mp4 = output_dir / f"{source_id}.mp4"

    if _is_direct_video_url(clean_url):
        async with httpx.AsyncClient(follow_redirects=True, timeout=120.0) as client:
            async with client.stream("GET", clean_url) as resp:
                resp.raise_for_status()
                with target_mp4.open("wb") as f:
                    async for chunk in resp.aiter_bytes(chunk_size=1024 * 256):
                        f.write(chunk)
        return target_mp4

    # Use yt-dlp for YouTube / Instagram / X / Drive public links (capped <=1080p to save RAM)
    output_template = str(output_dir / f"{source_id}.%(ext)s")
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "-f",
        "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best[height<=1080]",
        "--merge-output-format",
        "mp4",
        "-o",
        output_template,
        clean_url,
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        err_msg = stderr.decode("utf-8", errors="ignore").strip()
        short_err = re.sub(r"\s+", " ", err_msg)[-240:]
        raise RuntimeError(f"Failed to download video from URL: {short_err}")

    if target_mp4.exists():
        return target_mp4

    matches = list(output_dir.glob(f"{source_id}.*"))
    if not matches:
        raise RuntimeError("yt-dlp finished without producing a video file.")
    return matches[0]
