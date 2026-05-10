"""
YOLO inference for webcam frames (`backend/model/best.pt`).

- **Classify** checkpoints: uses top-1 `probs`.
- **Detect** checkpoints: area-weighted scores per class, smile-friendly uplift when neutral
  barely beats ``positive``; maps raw classes via ``RAW_TO_EXPRESSION`` / ``EMOTION_LABEL_MAP``.

Predict uses configurable ``imgsz`` and (for detect) ``conf`` from ``app.config``.
"""

from __future__ import annotations

import base64
import json
import logging
import threading
from pathlib import Path
from typing import Any

import numpy as np

from app.config import (
    EMOTION_LABEL_MAP_JSON,
    EMOTION_MODEL_PATH,
    EMOTION_PREDICT_IMGSZ,
    EMOTION_YOLO_CONF,
)

log = logging.getLogger(__name__)

SUPPORTED_EMOTIONS = ["neutral", "happy", "confused", "frustrated", "surprised", "unknown"]

# Default mapping — includes triplet checkpoints: negative/neutral/positive (valence)
_RAW_TO_EXPRESSION: dict[str, str] = {
    "neutral": "neutral",
    "calm": "neutral",
    "positive": "happy",
    "positivity": "happy",
    "negative": "frustrated",
    "negativity": "frustrated",
    "happy": "happy",
    "smile": "happy",
    "happiness": "happy",
    "joy": "happy",
    "sad": "confused",
    "sadness": "confused",
    "fear": "confused",
    "fearful": "confused",
    "angry": "frustrated",
    "anger": "frustrated",
    "disgust": "frustrated",
    "confused": "confused",
    "confusion": "confused",
    "frustrated": "frustrated",
    "frustration": "frustrated",
    "surprise": "surprised",
    "surprised": "surprised",
    "unknown": "unknown",
}

_model: Any = None
_model_lock = threading.Lock()
_load_error: str | None = None  # set only after a failed Ultralytics load (not missing file)


def _merged_label_map() -> dict[str, str]:
    m = dict(_RAW_TO_EXPRESSION)
    if EMOTION_LABEL_MAP_JSON:
        try:
            extra = json.loads(EMOTION_LABEL_MAP_JSON)
            if isinstance(extra, dict):
                m.update({str(k).lower().strip(): str(v).strip() for k, v in extra.items()})
        except json.JSONDecodeError as e:
            log.warning("EMOTION_LABEL_MAP is not valid JSON: %s", e)
    return m


def _normalize_key(label: str) -> str:
    return label.lower().strip().replace(" ", "_").replace("-", "_")


def _detect_pick_class(
    names: dict[Any, Any],
    confs: np.ndarray,
    clss: np.ndarray,
    xyxy: np.ndarray,
    label_map: dict[str, str],
) -> tuple[int, float]:
    """
    Pick a single class from YOLO detect boxes: per-class score = max(sqrt(area_norm) * conf).

    Triplet models often label subtle smiles as ``neutral`` while still emitting a solid
    ``positive`` box. We therefore:

    - Prefer ``happy`` when its score is within ~12% of the overall best score (true tie).
    - If the raw winner is ``neutral`` but ``positive`` is at least ~52% as strong as that
      winner, choose ``positive`` → happy (smile-friendly without overriding clear negative).
    """
    confs = np.asarray(confs, dtype=np.float64).reshape(-1)
    clss = np.asarray(clss, dtype=np.int64).reshape(-1)
    n = len(clss)
    if n == 0:
        return -1, 0.0

    w = xyxy[:, 2] - xyxy[:, 0]
    h = xyxy[:, 3] - xyxy[:, 1]
    areas = np.maximum(w * h, 1e-6)
    max_area = float(np.max(areas))
    geo = np.sqrt(areas / max_area)

    scores_by_class: dict[int, float] = {}
    conf_by_class: dict[int, float] = {}

    for j in range(n):
        cid = int(clss[j])
        c = float(confs[j])
        wscore = float(geo[j]) * c
        if wscore > scores_by_class.get(cid, -1.0):
            scores_by_class[cid] = wscore
            conf_by_class[cid] = c

    def raw_name(cid: int) -> str:
        raw = names.get(cid, names.get(str(cid), str(cid)))
        if isinstance(raw, (list, tuple)) and raw:
            raw = raw[0]
        return str(raw)

    best_naive = max(scores_by_class, key=scores_by_class.get)
    best_score = scores_by_class[best_naive]
    naive_expr = map_to_expression(raw_name(best_naive), label_map)

    happy_ids = [
        cid
        for cid in scores_by_class
        if map_to_expression(raw_name(cid), label_map) == "happy"
    ]

    best_cid: int = best_naive
    if happy_ids:
        best_happy = max(happy_ids, key=lambda c: scores_by_class[c])
        hs = scores_by_class[best_happy]
        near_win = hs >= best_score * 0.88
        smile_lift = naive_expr == "neutral" and hs >= best_score * 0.52
        if near_win or smile_lift:
            best_cid = best_happy

    return best_cid, float(conf_by_class.get(best_cid, 0.0))


def map_to_expression(raw: str, label_map: dict[str, str]) -> str:
    key = _normalize_key(str(raw))
    out = label_map.get(key, label_map.get(str(raw).lower().strip(), "neutral"))
    if out not in SUPPORTED_EMOTIONS:
        return "neutral"
    return out


def _resolve_model_path() -> Path:
    return Path(EMOTION_MODEL_PATH).expanduser().resolve()


def get_model():
    """Lazy-load YOLO model (thread-safe)."""
    global _model, _load_error

    with _model_lock:
        if _model is not None:
            return _model
        if _load_error is not None:
            return None

        path = _resolve_model_path()
        if not path.is_file():
            log.warning("Emotion model not found: %s — place best.pt here or set EMOTION_MODEL_PATH", path)
            return None

        try:
            from ultralytics import YOLO  # noqa: WPS433 — heavy import deferred

            _model = YOLO(str(path))
            log.info("Loaded emotion model from %s (task=%s)", path, getattr(_model, "task", "?"))
            return _model
        except Exception as e:
            _load_error = str(e)
            log.exception("Failed to load YOLO model: %s", e)
            return None


def analyze_frame(frame_b64: str) -> tuple[str, float]:
    """
    Decode a base64-encoded JPEG frame, run YOLO inference, return (expression, confidence).

    Supports:
    - **YOLO classify** checkpoints (``results.probs``).
    - **YOLO detect** checkpoints: per-class area×conf scores and near-tie preference for ``happy``.
    """
    label_map = _merged_label_map()

    if not frame_b64:
        return "neutral", 0.0

    model = get_model()
    if model is None:
        return "neutral", 0.35

    try:
        import cv2  # noqa: WPS433

        blob = base64.b64decode(frame_b64)
        arr = np.frombuffer(blob, dtype=np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if bgr is None:
            return "neutral", 0.0

        predict_kw: dict[str, Any] = dict(source=bgr, verbose=False, imgsz=EMOTION_PREDICT_IMGSZ)
        task = getattr(model, "task", None)
        if task == "detect":
            predict_kw["conf"] = EMOTION_YOLO_CONF

        results = model.predict(**predict_kw)
        if not results:
            return "neutral", 0.0

        r = results[0]
        probs = getattr(r, "probs", None)
        if probs is not None:
            top1 = int(probs.top1)
            conf = float(probs.top1conf)
            names = getattr(model, "names", {}) or {}
            raw = names.get(top1, str(top1))
            if isinstance(raw, (list, tuple)) and raw:
                raw = raw[0]
            expr = map_to_expression(str(raw), label_map)
            return expr, round(min(max(conf, 0.0), 1.0), 4)

        boxes = getattr(r, "boxes", None)
        if boxes is not None and len(boxes):
            import torch

            confs = boxes.conf
            clss = boxes.cls
            xyxy = boxes.xyxy
            if isinstance(confs, torch.Tensor):
                confs = confs.cpu().numpy()
            if isinstance(clss, torch.Tensor):
                clss = clss.cpu().numpy()
            if isinstance(xyxy, torch.Tensor):
                xyxy = xyxy.cpu().numpy()
            confs = np.asarray(confs, dtype=np.float64).reshape(-1)
            clss = np.asarray(clss, dtype=np.int64).reshape(-1)
            xyxy = np.asarray(xyxy, dtype=np.float64).reshape(-1, 4)

            names = getattr(model, "names", {}) or {}
            cid, conf = _detect_pick_class(names, confs, clss, xyxy, label_map)
            if cid < 0:
                return "neutral", 0.0
            raw = names.get(cid, names.get(str(cid), str(cid)))
            if isinstance(raw, (list, tuple)) and raw:
                raw = raw[0]
            expr = map_to_expression(str(raw), label_map)
            return expr, round(min(max(conf, 0.0), 1.0), 4)

        log.debug("No classification probs and no detection boxes in frame.")
        return "neutral", 0.0
    except Exception:
        log.exception("Emotion inference failed")
        return "neutral", 0.0


def emotion_model_status() -> dict[str, Any]:
    path = _resolve_model_path()
    return {
        "path": str(path),
        "exists": path.is_file(),
        "loaded": _model is not None,
        "error": _load_error,
        "backend": "ultralytics_yolo",
    }
