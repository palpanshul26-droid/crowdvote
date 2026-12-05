"""AI Viral Moment Analyzer powered by Gemini API (backend-only key)."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
import httpx

from app.config import settings
from app.models import ViralMoment
from app.services.caption_service import TranscriptSegment, transcribe_with_word_timestamps

logger = logging.getLogger(__name__)


def _build_prompt(transcript_lines: list[str], duration: float) -> str:
    min_len = 30 if duration >= 45 else max(5, int(duration * 0.4))
    max_len = 60 if duration >= 65 else max(min_len + 2, int(duration))
    transcript_block = "\n".join(transcript_lines[:240]) or "[No spoken dialogue detected — instrumental or visual clip]"

    return (
        "You are an expert short-form viral video editor (TikTok, Instagram Reels, YouTube Shorts).\n"
        f"Analyze this {duration:.1f}-second video transcript and identify 3 to 5 of the most engaging, high-retention segments.\n"
        f"Each segment MUST be between {min_len} and {max_len} seconds long, strictly within 0.0 and {duration:.1f} seconds.\n"
        "Return ONLY valid JSON matching this schema:\n"
        "{\n"
        '  "moments": [\n'
        "    {\n"
        '      "startTime": 12.5,\n'
        '      "endTime": 54.0,\n'
        '      "viralityScore": 92,\n'
        '      "title": "Short punchy hook title (max 8 words)",\n'
        '      "hookReason": "Why this moment hooks viewers in the first 3 seconds"\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        "TIMESTAMPED TRANSCRIPT:\n"
        f"{transcript_block}\n"
    )


def _extract_json_payload(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)


def _clamp_moments(raw_moments: list[dict], duration: float) -> list[ViralMoment]:
    validated: list[ViralMoment] = []
    for idx, item in enumerate(raw_moments):
        try:
            start = max(0.0, float(item.get("startTime", 0.0)))
            end = min(duration, float(item.get("endTime", duration)))
            if end - start < 3.0:
                end = min(duration, start + min(35.0, duration - start))
            if end - start < 2.0:
                continue
            score = max(1, min(100, int(round(float(item.get("viralityScore", 82))))))
            title = str(item.get("title") or f"Viral Clip #{idx + 1}").strip()[:90]
            reason = str(item.get("hookReason") or "Strong opening hook and pacing.").strip()[:220]
            validated.append(
                ViralMoment(
                    id=f"moment_{idx + 1}",
                    startTime=round(start, 2),
                    endTime=round(end, 2),
                    viralityScore=score,
                    title=title,
                    hookReason=reason,
                )
            )
        except (TypeError, ValueError):
            continue

    validated.sort(key=lambda m: m.viralityScore, reverse=True)
    return validated


def _heuristic_fallback_moments(
    segments: list[TranscriptSegment],
    duration: float,
) -> list[ViralMoment]:
    """Generate clean 30-60s candidate segments when Gemini API is unreachable."""
    if duration <= 5.0:
        return [
            ViralMoment(
                id="moment_1",
                startTime=0.0,
                endTime=round(max(1.0, duration), 2),
                viralityScore=85,
                title="Full Highlight Clip",
                hookReason="Short-form clip ready for vertical reframe and captions.",
            )
        ]

    target_len = 45.0 if duration >= 50.0 else max(4.0, duration * 0.75)
    step = max(15.0, duration / 3.0)
    moments: list[ViralMoment] = []

    cursor = 0.0
    idx = 0
    while cursor < duration - 3.0 and idx < 4:
        end = min(duration, cursor + target_len)
        if end - cursor < 4.0 and moments:
            break
        snippet = " ".join(
            s.text for s in segments if s.end >= cursor and s.start <= end
        ).strip()
        title = (snippet[:48] + "...") if len(snippet) > 48 else (snippet or f"Highlight Segment #{idx + 1}")
        moments.append(
            ViralMoment(
                id=f"moment_{idx + 1}",
                startTime=round(cursor, 2),
                endTime=round(end, 2),
                viralityScore=max(70, 91 - idx * 5),
                title=title,
                hookReason="Selected by transcript pacing and natural speech boundaries.",
            )
        )
        cursor += step
        idx += 1

    return moments


async def analyze_viral_moments(
    video_path: Path,
    duration: float,
    has_audio: bool,
    work_dir: Path,
) -> tuple[list[ViralMoment], str, str]:
    """Transcribe video and identify viral moments via Gemini API."""
    segments: list[TranscriptSegment] = []
    if has_audio:
        try:
            segments = transcribe_with_word_timestamps(video_path, work_dir)
        except Exception as exc:
            logger.warning("Pre-analysis transcription skipped: %s", exc)

    transcript_lines = [
        f"[{seg.start:.1f}s - {seg.end:.1f}s] {seg.text}"
        for seg in segments
    ]
    transcript_preview = " ".join(seg.text for seg in segments[:8]).strip()

    if not settings.GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY missing; returning heuristic moments.")
        return _heuristic_fallback_moments(segments, duration), transcript_preview, "heuristic-no-key"

    prompt = _build_prompt(transcript_lines, duration)
    candidate_models = [settings.GEMINI_MODEL, *settings.GEMINI_FALLBACK_MODELS]
    seen: set[str] = set()
    ordered_models = [m for m in candidate_models if m and not (m in seen or seen.add(m))]

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.35,
            "responseMimeType": "application/json",
        },
    }

    last_error = ""
    async with httpx.AsyncClient(timeout=45.0) as client:
        for model_name in ordered_models:
            endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
            try:
                resp = await client.post(
                    endpoint,
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": settings.GEMINI_API_KEY,
                    },
                    json=payload,
                )
                if resp.status_code in (400, 404):
                    last_error = f"{model_name}: HTTP {resp.status_code}"
                    continue
                resp.raise_for_status()
                data = resp.json()
                text_out = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                )
                parsed = _extract_json_payload(text_out)
                moments = _clamp_moments(parsed.get("moments", []), duration)
                if moments:
                    return moments, transcript_preview, f"gemini:{model_name}"
            except Exception as exc:
                last_error = f"{model_name}: {exc}"
                logger.warning("Gemini call failed on %s: %s", model_name, exc)

    logger.warning("All Gemini models failed (%s); using heuristic fallback.", last_error)
    return _heuristic_fallback_moments(segments, duration), transcript_preview, "heuristic-fallback"
