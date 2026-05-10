"""
FastAPI application entry — parity with the former Express backend.
Run from the `backend` directory:
  pip install -r requirements.txt
  uvicorn app.main:app --host 0.0.0.0 --port 3001 --reload
"""

from __future__ import annotations

import asyncio
import logging
import traceback
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.config import IS_DEV, PORT
from app.db import close_db, init_db
from app.limiter import limiter
from app.routers import assessments, auth, emotion, lessons, predict, questions, reports, responses
from app.services.yolo_expression import emotion_model_status, get_model

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("stem_api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    log.info("MongoDB (Beanie) initialized")

    async def _warm_emotion_model() -> None:
        try:
            await asyncio.to_thread(get_model)
            log.info("Emotion YOLO loaded (or skipped if no weights) — frames will use this model.")
        except Exception:
            log.exception("Emotion model warmup failed")

    asyncio.create_task(_warm_emotion_model())
    yield
    await close_db()


app = FastAPI(lifespan=lifespan, title="STEM Assessment Backend")
app.state.limiter = limiter

# CORS registered *before* SlowAPIMiddleware so SlowAPI wraps the inner app; OPTIONS / error
# responses still pass through CORSMiddleware and get Access-Control-Allow-Origin.
_ALLOW_LOCAL = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(_ALLOW_LOCAL),
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1):\d+$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(SlowAPIMiddleware)


async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"success": False, "message": "Too many attempts. Please try again in 15 minutes."},
    )


app.add_exception_handler(RateLimitExceeded, rate_limit_handler)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    d = exc.detail
    if isinstance(d, dict) and "message" in d:
        return JSONResponse(status_code=exc.status_code, content=d)
    if isinstance(d, str):
        return JSONResponse(status_code=exc.status_code, content={"success": False, "message": d})
    return JSONResponse(status_code=exc.status_code, content={"success": False, "message": str(d)})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    body: dict = {"success": False, "message": str(exc)}
    if IS_DEV:
        body["stack"] = traceback.format_exc()
    return JSONResponse(status_code=500, content=body)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "STEM Assessment Backend",
        "timestamp": datetime.now(UTC).isoformat(),
        "emotionModel": emotion_model_status(),
    }


app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(emotion.router, prefix="/api", tags=["emotion"])
app.include_router(lessons.router, prefix="/api/lessons", tags=["lessons"])
app.include_router(assessments.router, prefix="/api/assessments", tags=["assessments"])
app.include_router(responses.router, prefix="/api/responses", tags=["responses"])
app.include_router(predict.router, prefix="/api/predict-learning-state", tags=["predict"])
app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
app.include_router(questions.router, prefix="/api/questions", tags=["questions"])


def main():
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=PORT, reload=IS_DEV)


if __name__ == "__main__":
    main()
