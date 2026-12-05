"""VyralClipper FastAPI backend server."""

from __future__ import annotations

import logging
import re
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import CAPTION_STYLES, PLANS, settings
from app.models import (
    AnalyzeResponse,
    AnalyzeUrlRequest,
    RenderClipRequest,
    RenderClipResponse,
)
from app.services.downloader import download_video_from_url, probe_video
from app.services.gemini_analyzer import analyze_viral_moments
from app.services.video_pipeline import render_clip_sequential

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="VyralClipper Zero-Cost AI Video API",
    version="1.0.0",
    description="OpusClip-style AI viral clipping, 9:16 face reframe, audio enhance, and animated captions.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SOURCES_DIR = settings.WORK_DIR / "sources"
SOURCES_DIR.mkdir(parents=True, exist_ok=True)


def _find_source_file(source_id: str) -> Path:
    if not re.fullmatch(r"[a-zA-Z0-9_-]{6,32}", source_id):
        raise HTTPException(status_code=400, detail="Invalid sourceId format.")
    matches = list(SOURCES_DIR.glob(f"{source_id}.*"))
    if not matches:
        raise HTTPException(status_code=404, detail="Source video not found or expired.")
    return matches[0]


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "geminiConfigured": bool(settings.GEMINI_API_KEY),
        "whisperModel": settings.WHISPER_MODEL,
    }


@app.get("/api/meta")
def get_metadata():
    return {
        "plans": list(PLANS.values()),
        "captionStyles": list(CAPTION_STYLES.values()),
    }


@app.post("/api/analyze/upload", response_model=AnalyzeResponse)
async def analyze_uploaded_video(file: UploadFile = File(...)):
    source_id = uuid.uuid4().hex[:12]
    suffix = Path(file.filename or "video.mp4").suffix.lower()
    if suffix not in (".mp4", ".mov", ".webm", ".mkv", ".m4v"):
        suffix = ".mp4"
    target_path = SOURCES_DIR / f"{source_id}{suffix}"

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    written = 0
    try:
        with target_path.open("wb") as out_f:
            while chunk := await file.read(1024 * 512):
                written += len(chunk)
                if written > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds {settings.MAX_UPLOAD_MB}MB upload limit.",
                    )
                out_f.write(chunk)

        meta = probe_video(target_path)
        moments, preview, source_tag = await analyze_viral_moments(
            video_path=target_path,
            duration=meta.duration,
            has_audio=meta.has_audio,
            work_dir=settings.WORK_DIR,
        )
        return AnalyzeResponse(
            sourceId=source_id,
            duration=meta.duration,
            width=meta.width,
            height=meta.height,
            fps=meta.fps,
            transcriptPreview=preview,
            moments=moments,
            analyzerSource=source_tag,
        )
    except HTTPException:
        target_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        target_path.unlink(missing_ok=True)
        logger.exception("Upload analysis failed")
        raise HTTPException(status_code=400, detail=f"Failed to process video: {exc}") from exc


@app.post("/api/analyze/url", response_model=AnalyzeResponse)
async def analyze_video_url(payload: AnalyzeUrlRequest):
    source_id = uuid.uuid4().hex[:12]
    downloaded_path: Path | None = None
    try:
        downloaded_path = await download_video_from_url(
            url=payload.url,
            output_dir=SOURCES_DIR,
            source_id=source_id,
        )
        meta = probe_video(downloaded_path)
        moments, preview, source_tag = await analyze_viral_moments(
            video_path=downloaded_path,
            duration=meta.duration,
            has_audio=meta.has_audio,
            work_dir=settings.WORK_DIR,
        )
        return AnalyzeResponse(
            sourceId=source_id,
            duration=meta.duration,
            width=meta.width,
            height=meta.height,
            fps=meta.fps,
            transcriptPreview=preview,
            moments=moments,
            analyzerSource=source_tag,
        )
    except Exception as exc:
        if downloaded_path and downloaded_path.exists():
            downloaded_path.unlink(missing_ok=True)
        logger.exception("URL analysis failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/clips/render", response_model=RenderClipResponse)
async def render_clip(payload: RenderClipRequest):
    source_path = _find_source_file(payload.sourceId)
    if payload.endTime <= payload.startTime:
        raise HTTPException(status_code=400, detail="endTime must be greater than startTime.")
    try:
        return await render_clip_sequential(source_path, payload)
    except Exception as exc:
        logger.exception("Clip rendering failed")
        raise HTTPException(status_code=500, detail=f"Clip rendering error: {exc}") from exc


@app.get("/api/clips/{filename}")
def download_rendered_clip(filename: str):
    if not re.fullmatch(r"vyral_[a-f0-9]{12}\.mp4", filename):
        raise HTTPException(status_code=400, detail="Invalid clip filename.")
    clip_path = (settings.EXPORT_DIR / filename).resolve()
    if not clip_path.is_file() or clip_path.parent != settings.EXPORT_DIR:
        raise HTTPException(status_code=404, detail="Clip not found.")
    return FileResponse(
        path=clip_path,
        media_type="video/mp4",
        filename=filename,
    )


@app.delete("/api/sources/{source_id}")
def cleanup_source(source_id: str):
    source_path = _find_source_file(source_id)
    source_path.unlink(missing_ok=True)
    return {"deleted": source_id}
