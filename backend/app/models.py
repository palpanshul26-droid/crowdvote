"""Pydantic schemas for VyralClipper API requests and responses."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


PlanId = Literal["free", "pro_299", "studio_1200"]
QualityId = Literal["1080p", "4k", "4k60"]


class ViralMoment(BaseModel):
    id: str
    startTime: float = Field(..., ge=0.0, description="Clip start in seconds")
    endTime: float = Field(..., gt=0.0, description="Clip end in seconds")
    viralityScore: int = Field(..., ge=0, le=100)
    title: str
    hookReason: str


class AnalyzeUrlRequest(BaseModel):
    url: str = Field(..., min_length=5)
    uid: Optional[str] = None


class AnalyzeResponse(BaseModel):
    sourceId: str
    duration: float
    width: int
    height: int
    fps: float
    transcriptPreview: str
    moments: list[ViralMoment]
    analyzerSource: str = "gemini"


class RenderClipRequest(BaseModel):
    sourceId: str
    startTime: float = Field(..., ge=0.0)
    endTime: float = Field(..., gt=0.0)
    enableReframe: bool = True
    enableAudioEnhance: bool = True
    enableCaptions: bool = True
    captionStyle: str = "classic_clean"
    plan: PlanId = "free"
    quality: QualityId = "1080p"
    uid: Optional[str] = None


class RenderClipResponse(BaseModel):
    clipId: str
    downloadUrl: str
    duration: float
    width: int
    height: int
    fps: int
    watermarkApplied: bool
    captionStyle: str
    audioEnhanced: bool
    reframed: bool
    wordCount: int
