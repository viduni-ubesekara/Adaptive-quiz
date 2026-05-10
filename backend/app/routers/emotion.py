"""Webcam frame → expression (same contract as ml-service POST /detect-emotion)."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.yolo_expression import SUPPORTED_EMOTIONS, analyze_frame

router = APIRouter()


class EmotionRequest(BaseModel):
    frame: str = Field("", description="Base64-encoded JPEG frame (no data: URL prefix)")


class EmotionResponse(BaseModel):
    detectedExpression: str
    confidence: float
    supportedEmotions: list[str]


@router.post("/detect-emotion", response_model=EmotionResponse)
async def detect_emotion(req: EmotionRequest):
    """
    Analyze one webcam frame using ``backend/model/best.pt``.

    Loads an Ultralytics YOLO **classify** or **detect** checkpoint: classify uses ``probs``;
    detect uses the highest-confidence bounding box class as the expression label.

    Public endpoint (no JWT) — same JSON contract as the former ML service ``/detect-emotion``.
    """
    expression, confidence = await asyncio.to_thread(analyze_frame, req.frame)
    return EmotionResponse(
        detectedExpression=expression,
        confidence=confidence,
        supportedEmotions=list(SUPPORTED_EMOTIONS),
    )
