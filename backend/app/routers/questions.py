"""PDF → question generation via ML service."""

import logging
from typing import Any

import httpx
from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

from app.documents import Question
from app.utils import ML_SERVICE_URL, document_legacy, ml_error_detail

router = APIRouter()
log = logging.getLogger(__name__)

MAX_SIZE = 20 * 1024 * 1024
ALLOWED = {"application/pdf"}
# First Hugging Face + T5 load can exceed 180s — long read avoids false timeouts.
_HTTPX_GENERATE_TIMEOUT = httpx.Timeout(600.0, connect=120.0, pool=None)


@router.post("/generate")
async def generate_questions(
    pdf: UploadFile = File(...),
    lessonId: str = Form("auto"),
    conceptTag: str = Form("General"),
    numQuestions: str = Form("9"),
):
    mime = pdf.content_type or ""
    if mime not in ALLOWED:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "Only PDF files are allowed."},
        )

    raw = await pdf.read()
    if len(raw) > MAX_SIZE:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "PDF exceeds 20 MB limit"},
        )

    filename = pdf.filename or "upload.pdf"

    files = {"pdf": (filename, raw, mime or "application/pdf")}
    data = {"conceptTag": conceptTag, "numQuestions": numQuestions}

    try:
        async with httpx.AsyncClient(timeout=_HTTPX_GENERATE_TIMEOUT) as client:
            url = f"{ML_SERVICE_URL.rstrip('/')}/generate-questions"
            ml_res = await client.post(url, files=files, data=data)
            ml_res.raise_for_status()
            try:
                ml_data = ml_res.json()
            except ValueError as je:
                log.warning("ML response was not JSON: %s", je)
                snippet = (ml_res.text or "")[:500]
                return JSONResponse(
                    status_code=502,
                    content={
                        "success": False,
                        "cause": "ml_bad_response",
                        "message": f"PDF service returned invalid JSON ({je}). Body starts with: {snippet!r}",
                    },
                )
    except httpx.HTTPStatusError as e:
        log.exception("ML generate-questions returned HTTP error")
        detail = ml_error_detail(e)
        return JSONResponse(
            status_code=502,
            content={
                "success": False,
                "cause": "ml_upstream_error",
                "message": f"PDF question generator failed ({e.response.status_code}): {detail}",
            },
        )
    except httpx.RequestError as e:
        log.exception("Cannot reach ML service for generate-questions")
        hint = (
            " — start the PDF/ML API on port 8000 from folder `ml-service`, e.g.: "
            "`../backend/.venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000` "
            "(install `backend/requirements-ml.txt` into that venv if imports fail; "
            "the old `ml-service/venv` may be invalid if Python was moved)."
        )
        return JSONResponse(
            status_code=502,
            content={
                "success": False,
                "cause": "ml_unreachable",
                "message": f"Cannot reach the PDF service at {ML_SERVICE_URL}: {ml_error_detail(e)}{hint}",
            },
        )
    questions_bucket: dict[str, Any] = ml_data.get("questions") or {}
    saved: dict[str, list] = {"level1": [], "level2": [], "level3": []}
    errors: list[str] = []

    for level_key, qlist in questions_bucket.items():
        if not isinstance(qlist, list):
            continue
        for q in qlist:
            try:
                doc = Question(
                    questionId=q["questionId"],
                    lessonId=lessonId,
                    questionText=q["questionText"],
                    options=q["options"],
                    correctAnswer=q["correctAnswer"],
                    hint=q["hint"],
                    shortTheoryExplanation=q["shortTheoryExplanation"],
                    conceptTag=q.get("conceptTag") or conceptTag,
                    quizLevel=int(q["quizLevel"]),
                    source="pdf_generated",
                )
                await doc.insert()
                saved.setdefault(level_key, []).append(document_legacy(doc))
            except Exception as ex:  # noqa: BLE001
                errors.append(str(ex))

    total = sum(len(v) for v in saved.values())
    out: dict[str, Any] = {
        "success": True,
        "message": f"Generated {total} questions from PDF",
        "questions": saved,
    }
    if errors:
        out["warnings"] = errors
    return JSONResponse(status_code=201, content=out)
