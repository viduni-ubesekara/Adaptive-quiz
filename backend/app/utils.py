"""Helpers shared across routes."""
from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import httpx
import jwt

from app.config import JWT_EXPIRE_DAYS, JWT_SECRET, ML_SERVICE_URL
from app.documents import AssessmentReport, Lesson, Question, Student, StudentResponse

def pick_random(arr: list[Any], n: int) -> list[Any]:
    if len(arr) <= n:
        return arr
    idx = list(range(len(arr)))
    random.shuffle(idx)
    return [arr[i] for i in idx[:n]]


QUESTIONS_PER_LEVEL = 3


def hash_password(plain: str) -> str:
    # Native bcrypt; passlib+bcrypt≥5 rejects short passwords with a bogus 72‑byte error.
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("ascii")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("ascii"))
    except ValueError:
        return False


def generate_token(student_id: str) -> str:
    exp = datetime.now(UTC) + timedelta(days=JWT_EXPIRE_DAYS)
    return jwt.encode({"id": student_id, "exp": exp}, JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> str:
    payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    return str(payload["id"])


def document_legacy(
    doc: Lesson | Question | Student | StudentResponse | AssessmentReport | Any,
) -> dict[str, Any]:
    """Match Mongoose-ish JSON: _id string, camelCase keys as on model."""
    raw = doc.model_dump(mode="python")
    oid = getattr(doc, "id", None)
    if oid is not None:
        raw["_id"] = str(oid)
    raw.pop("id", None)
    return raw


async def ml_post_json(path: str, json: dict[str, Any], timeout_s: float = 60.0) -> dict[str, Any]:
    url = f"{ML_SERVICE_URL.rstrip('/')}{path}"
    async with httpx.AsyncClient(timeout=timeout_s) as client:
        r = await client.post(url, json=json)
        r.raise_for_status()
        return r.json()


def ml_error_detail(exc: BaseException) -> str:
    if isinstance(exc, httpx.HTTPStatusError) and exc.response is not None:
        try:
            body = exc.response.json()
            return str(body.get("detail") or body.get("error") or exc.response.text)
        except Exception:
            return exc.response.text or str(exc)
    return str(exc)


def rule_based_fallback(
    correctness: Any,
    response_time: Any,
    answer_changes: int | float,
    detected_expression: str,
) -> str:
    learning_state = "partial_understanding"
    confused_exprs = {"confused", "frustrated"}
    corr = correctness
    det = detected_expression or "neutral"
    rt = float(response_time or 0)
    ach = float(answer_changes or 0)

    if corr == 1 and rt < 15 and det not in confused_exprs:
        learning_state = "strong_understanding"
    elif corr == 0 and det in confused_exprs:
        learning_state = "needs_hint"
    elif corr == 0 or rt > 30 or ach > 2:
        learning_state = "weak_understanding"

    return learning_state
