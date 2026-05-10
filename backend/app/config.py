import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

_BACKEND_ROOT = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "on")


MONGO_URI = os.getenv("MONGO_URI", "")
JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "7"))
# Prefer 127.0.0.1 on Windows — "localhost" can resolve to ::1 while ML binds IPv4-only.
ML_SERVICE_URL = os.getenv("ML_SERVICE_URL", "http://127.0.0.1:8000")
PORT = int(os.getenv("PORT", "3001"))
NODE_ENV = os.getenv("NODE_ENV", os.getenv("ENV", "development"))
IS_DEV = _env_bool("DEBUG", NODE_ENV.lower() == "development")

# Webcam / frame analysis — Ultralytics checkpoint (backend/model/best.pt)
EMOTION_MODEL_PATH = os.getenv("EMOTION_MODEL_PATH", str(_BACKEND_ROOT / "model" / "best.pt"))
# Optional JSON object: raw class name → expression, e.g. {"class0":"happy","Angry":"frustrated"}
EMOTION_LABEL_MAP_JSON = os.getenv("EMOTION_LABEL_MAP", "").strip()
# YOLO predict: inputs larger than 320×240 webcam help small-face detect models
EMOTION_PREDICT_IMGSZ = int(os.getenv("EMOTION_PREDICT_IMGSZ", "640"))
# Confidence threshold for *detect* models (boxes below this are discarded by YOLO).
# Valence-style models often emit 0.15–0.45 on webcam; 0.2 was dropping many positive boxes.
EMOTION_YOLO_CONF = float(os.getenv("EMOTION_YOLO_CONF", "0.12"))
