"""Application configuration, subscription tier rules, and caption style definitions."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Runtime settings loaded from environment variables."""

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    GEMINI_FALLBACK_MODELS: tuple[str, ...] = (
        "gemini-2.5-flash-lite",
        "gemini-2.5-flash",
        "gemini-2.0-flash",
    )
    WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "tiny")
    WHISPER_COMPUTE_TYPE: str = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    WORK_DIR: Path = (BASE_DIR / os.getenv("WORK_DIR", "./tmp_work")).resolve()
    EXPORT_DIR: Path = (BASE_DIR / os.getenv("EXPORT_DIR", "./exports")).resolve()
    ALLOWED_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:5173,http://localhost:3000",
        ).split(",")
        if origin.strip()
    ]
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "500"))


settings = Settings()
settings.WORK_DIR.mkdir(parents=True, exist_ok=True)
settings.EXPORT_DIR.mkdir(parents=True, exist_ok=True)


# Subscription plans and capabilities
PLANS: dict[str, dict] = {
    "free": {
        "id": "free",
        "name": "Free",
        "priceInr": 0,
        "dailyClipLimit": 5,
        "watermark": True,
        "maxQuality": "1080p",
        "maxFps": 30,
        "allowedTiers": ["free"],
        "audioMode": "basic",
    },
    "pro_299": {
        "id": "pro_299",
        "name": "Pro Pack",
        "priceInr": 299,
        "dailyClipLimit": 20,
        "watermark": False,
        "maxQuality": "4k",
        "maxFps": 30,
        "allowedTiers": ["free", "pro"],
        "audioMode": "studio",
    },
    "studio_1200": {
        "id": "studio_1200",
        "name": "Studio Membership",
        "priceInr": 1200,
        "dailyClipLimit": 100,
        "watermark": False,
        "maxQuality": "4k60",
        "maxFps": 60,
        "allowedTiers": ["free", "pro", "studio"],
        "audioMode": "studio",
    },
}


# 14 Caption Animation Styles grouped by plan tier
CAPTION_STYLES: dict[str, dict] = {
    # Free Tier (4)
    "classic_clean": {
        "id": "classic_clean",
        "name": "Classic Clean",
        "tier": "free",
        "description": "Crisp white subtitles with balanced dark outline",
    },
    "pop_in_bold": {
        "id": "pop_in_bold",
        "name": "Pop-In Bold",
        "tier": "free",
        "description": "Punchy uppercase words that scale in on cue",
    },
    "minimalist_glass": {
        "id": "minimalist_glass",
        "name": "Minimalist Glass",
        "tier": "free",
        "description": "Soft translucent pill backing with clean sans type",
    },
    "karaoke_highlight": {
        "id": "karaoke_highlight",
        "name": "Karaoke Highlight",
        "tier": "free",
        "description": "Word-by-word golden highlight synced to speech",
    },
    # Pro (₹299) Tier (5)
    "hormozi_bounce": {
        "id": "hormozi_bounce",
        "name": "Hormozi Bounce",
        "tier": "pro",
        "description": "High-retention green/yellow emphasis with spring bounce",
    },
    "neon_glow": {
        "id": "neon_glow",
        "name": "Neon Glow",
        "tier": "pro",
        "description": "Electric cyan glow outline for dark/moody clips",
    },
    "kinetic_slide": {
        "id": "kinetic_slide",
        "name": "Kinetic Slide",
        "tier": "pro",
        "description": "Smooth upward slide-in with rapid fade transition",
    },
    "typewriter_pulse": {
        "id": "typewriter_pulse",
        "name": "Typewriter Pulse",
        "tier": "pro",
        "description": "Sequential word reveal with rhythmic cursor pulse",
    },
    "word_zoom": {
        "id": "word_zoom",
        "name": "Word-by-Word Zoom",
        "tier": "pro",
        "description": "Single-word spotlight zoom for fast-paced hooks",
    },
    # Studio (₹1,200) Tier (5)
    "floating_3d_shadow": {
        "id": "floating_3d_shadow",
        "name": "3D Floating Shadow",
        "tier": "studio",
        "description": "Deep layered 3D drop shadow with subtle lift motion",
    },
    "glitch_cyber": {
        "id": "glitch_cyber",
        "name": "Glitch Cyber",
        "tier": "studio",
        "description": "RGB split-flash impact styling for tech & gaming",
    },
    "split_color_viral": {
        "id": "split_color_viral",
        "name": "Split-Color Viral",
        "tier": "studio",
        "description": "Alternating coral & mint emphasis per spoken keyword",
    },
    "elastic_wave": {
        "id": "elastic_wave",
        "name": "Elastic Wave",
        "tier": "studio",
        "description": "Elastic overshoot bounce synced to cadence",
    },
    "custom_font_clean": {
        "id": "custom_font_clean",
        "name": "Custom Font & No Watermark",
        "tier": "studio",
        "description": "Editorial serif-bold hybrid with clean watermark-free frame",
    },
}


QUALITY_PRESETS: dict[str, dict] = {
    "1080p": {"width": 1080, "height": 1920, "fps": 30, "crf": "22"},
    "4k": {"width": 2160, "height": 3840, "fps": 30, "crf": "20"},
    "4k60": {"width": 2160, "height": 3840, "fps": 60, "crf": "19"},
}
