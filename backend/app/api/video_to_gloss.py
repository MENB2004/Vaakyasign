import json
import logging
import importlib
from pathlib import Path

import cv2
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse

from app.utils.fileops import save_upload_file, remove_file

logger = logging.getLogger(__name__)
router = APIRouter()

# ------------------------------------------------------------
# File extensions
# ------------------------------------------------------------
_VIDEO_EXTS = {".mp4", ".webm", ".mov", ".avi", ".mkv"}

# ------------------------------------------------------------
# Load gloss → text mapping
# ------------------------------------------------------------
_GLOSS_MAP = {}
try:
    gm_path = Path(__file__).resolve().parent.parent.parent / "models" / "gloss_to_text.json"
    if gm_path.exists():
        with gm_path.open("r", encoding="utf-8") as fh:
            _GLOSS_MAP = json.load(fh)
            logger.info("Loaded gloss_to_text.json with %d entries", len(_GLOSS_MAP))
except Exception as e:
    logger.exception("Failed to load gloss_to_text.json: %s", e)

# ------------------------------------------------------------
# Utility: video duration
# ------------------------------------------------------------
def _get_video_duration(video_path: str) -> float:
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    cap.release()
    return frames / fps if fps > 0 else 0.0

# ------------------------------------------------------------
# Load real inference handlers
# ------------------------------------------------------------
def _get_real_model():
    try:
        return importlib.import_module("app.models.real_model")
    except Exception as e:
        logger.exception("Real model unavailable: %s", e)
        raise RuntimeError("Real model not loaded") from e

def _call_word_handler(handler, video_path: str):
    res = handler(video_path)
    if isinstance(res, (list, tuple)):
        if len(res) == 3:
            return res[0], res[1], float(res[2])
        if len(res) == 2:
            return res[0], res[1], 0.0
    return "UNKNOWN", "", 0.0

# ------------------------------------------------------------
# API: video → gloss
# ------------------------------------------------------------
@router.post("/")
async def video2gloss(
    file: UploadFile = File(...),
    mode: str = Form("auto")  # auto | single | continuous
):
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="Video file is required")

    saved_path = None

    try:
        # ----------------------------------------------------
        # Save uploaded file
        # ----------------------------------------------------
        saved_path = save_upload_file(file)
        ext = Path(saved_path).suffix.lower()

        if ext not in _VIDEO_EXTS:
            raise HTTPException(status_code=400, detail="Unsupported video format")

        # ----------------------------------------------------
        # Load model functions
        # ----------------------------------------------------
        rm = _get_real_model()
        word_fn = getattr(rm, "video_to_gloss_and_text", None)
        seq_fn = getattr(rm, "video_to_gloss_sequence", None)

        if not callable(word_fn):
            raise RuntimeError("Word-level model unavailable")

        # ----------------------------------------------------
        # Decide inference mode
        # ----------------------------------------------------
        duration = _get_video_duration(saved_path)
        final_mode = mode.lower()

        if final_mode == "auto":
            # The vakyasign_subset_v1 model is trained on uniformly sampled frames
            # across the whole video, treating entire sentences as single classes.
            # Sliding window continuous mode breaks the temporal dynamics.
            final_mode = "single"

        logger.info("Inference mode=%s duration=%.2fs", final_mode, duration)

        # ----------------------------------------------------
        # Continuous (sentence-level)
        # ----------------------------------------------------
        if final_mode == "continuous" and callable(seq_fn):
            result = seq_fn(saved_path)

            logger.info(
                "Sentence inference result: gloss_seq=%s transcript='%s'",
                result.get("gloss_sequence", []),
                result.get("transcript", "")
            )

            return JSONResponse({
                "mode": "sentence",
                "gloss_sequence": result.get("gloss_sequence", []),
                "text_sequence": result.get("text_sequence", []),
                "transcript": result.get("transcript", "")
            })

        # ----------------------------------------------------
        # Single-word inference (default)
        # ----------------------------------------------------
        gloss, text, conf = _call_word_handler(word_fn, saved_path)

        if not text and gloss:
            text = _GLOSS_MAP.get(gloss, "")

        logger.info(
            "Single inference gloss=%s text_present=%s conf=%.3f",
            gloss, bool(text), conf
        )

        return JSONResponse({
            "mode": "word",
            "gloss": gloss,
            "text": text,
            "confidence": conf
        })

    except RuntimeError as e:
        logger.error("RuntimeError in video2gloss: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        logger.exception("video2gloss unexpected failure: %s", e)
        raise HTTPException(status_code=500, detail=f"Video processing failed: {str(e)}") from e
    finally:
        if saved_path:
            try:
                remove_file(saved_path)
            except Exception:
                logger.exception("Failed to delete temp file %s", saved_path)
