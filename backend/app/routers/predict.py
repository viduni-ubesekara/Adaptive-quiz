"""Proxy to FastAPI ML service for learning-state prediction."""

import logging
from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.deps import StudentDep
from app.utils import ml_post_json, rule_based_fallback

router = APIRouter()
log = logging.getLogger(__name__)


@router.post("")
async def predict_learning_state(_student: StudentDep, body: dict[str, Any]):
    correctness = body.get("correctness")
    response_time = body.get("responseTime")
    answer_changes = body.get("answerChanges") or 0
    quiz_level = body.get("quizLevel")
    detected_expression = body.get("detectedExpression") or "neutral"

    if correctness is None or not response_time or quiz_level is None:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "Missing prediction input features"},
        )

    payload = {
        "correctness": correctness,
        "responseTime": response_time,
        "answerChanges": answer_changes,
        "quizLevel": quiz_level,
        "detectedExpression": detected_expression or "neutral",
    }

    try:
        ml_data = await ml_post_json("/predict", payload, timeout_s=60.0)
        return {
            "success": True,
            "learningState": ml_data.get("learningState"),
            "confidence": ml_data.get("confidence"),
            "inputFeatures": ml_data.get("inputFeatures"),
        }
    except Exception as e:
        log.warning("ML service unavailable, using rule-based fallback: %s", e)
        learning_state = rule_based_fallback(
            correctness,
            response_time,
            answer_changes,
            str(detected_expression),
        )
        return {
            "success": True,
            "learningState": learning_state,
            "confidence": None,
            "fallback": True,
            "message": "ML service unavailable; rule-based fallback used",
        }
