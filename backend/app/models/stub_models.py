# backend/app/models/stub_models.py
"""
Stub / fallback model utilities for VaakyaSign.

This module:
 - looks for a checkpoint and gloss map under backend/models/
 - if a real checkpoint is present, attempts to load it (best-effort)
 - otherwise provides lightweight stub inference that returns (gloss, text, confidence)
"""

from typing import Tuple, Dict, Optional
from pathlib import Path
import logging
import random
import json
from deep_translator import GoogleTranslator
import re

import torch
import torch.nn as nn
from torchvision.models.video import r3d_18
import cv2
import numpy as np

logger = logging.getLogger(__name__)

# Standardized base dir like real_model.py
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/
CKPT_PATH = BASE_DIR / "models" / "isl_r3d.pth"
GLOSS_MAP_PATH = BASE_DIR / "models" / "gloss_to_text.json"

_MODEL: Optional[torch.nn.Module] = None
_CLASSES: list = []
_DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
_GLOSS_MAP: Dict[str, str] = {}  # gloss -> text mapping (e.g., Malayalam)

# Try to import weights enum name for compatibility; fallback to None for older torchvision.
try:
    from torchvision.models.video import R3D_18_Weights  # type: ignore
except Exception:
    R3D_18_Weights = None  # type: ignore

def _load_gloss_map():
    global _GLOSS_MAP
    try:
        if GLOSS_MAP_PATH.exists():
            with GLOSS_MAP_PATH.open("r", encoding="utf-8") as fh:
                _GLOSS_MAP = json.load(fh)
                logger.info("Loaded gloss_to_text.json with %d entries", len(_GLOSS_MAP))
                return
    except Exception:
        logger.exception("Failed to load gloss_to_text.json from %s", GLOSS_MAP_PATH)
    # fallback mapping
    _GLOSS_MAP = {
        "HELLO": "ഹലോ",
        "THANK_YOU": "നന്ദി",
        "INTRO": "പരിചയം",
    }

def initialize_models(model_dir: str | Path | None = None):
    """
    Try to load real model if present; otherwise remain in stub fallback mode.
    """
    global _MODEL, _CLASSES
    _load_gloss_map()

    # allow override via model_dir param
    ckpt = Path(model_dir) / "isl_r3d.pth" if model_dir else CKPT_PATH

    if not ckpt.exists():
        logger.warning("Model file not found: %s — using stub inference.", ckpt)
        _MODEL = None
        _CLASSES = list(_GLOSS_MAP.keys())
        return

    try:
        data = torch.load(str(ckpt), map_location=_DEVICE)
        _CLASSES = data.get("classes", list(_GLOSS_MAP.keys()))

        # build r3d model in a compatibility-safe way
        try:
            if R3D_18_Weights is not None:
                model = r3d_18(weights=None)
            else:
                model = r3d_18(pretrained=False)
        except Exception:
            # final fallback
            model = r3d_18(pretrained=False)

        model.fc = nn.Linear(model.fc.in_features, len(_CLASSES))
        # support both state-dict and full checkpoint formats
        state = data.get("model_state", data)

        # clean module. prefix if present
        if isinstance(state, dict):
            cleaned = {}
            for k, v in state.items():
                nk = k[len("module."):] if k.startswith("module.") else k
                cleaned[nk] = v
            try:
                model.load_state_dict(cleaned)
            except RuntimeError:
                logger.warning("Strict load failed for stub model; trying strict=False")
                model.load_state_dict(cleaned, strict=False)
        else:
            model.load_state_dict(state)

        model.to(_DEVICE).eval()
        _MODEL = model
        logger.info("Loaded model with %d classes from %s", len(_CLASSES), ckpt)
    except Exception:
        logger.exception("Failed to load model from %s; continuing with stub.", ckpt)
        _MODEL = None
        _CLASSES = list(_GLOSS_MAP.keys())

def reload_gloss_map():
    """
    Reload gloss_to_text mapping from disk into the running module.
    Call this after updating backend/models/gloss_to_text.json to pick up changes.
    """
    global _GLOSS_MAP
    try:
        if GLOSS_MAP_PATH.exists():
            with GLOSS_MAP_PATH.open("r", encoding="utf-8") as fh:
                _GLOSS_MAP = json.load(fh)
            logger.info("Reloaded gloss_to_text mapping from %s", GLOSS_MAP_PATH)
        else:
            _GLOSS_MAP = {}
            logger.info("gloss_to_text.json not found at %s; cleared mapping", GLOSS_MAP_PATH)
    except Exception as e:
        logger.exception("Failed to reload gloss_to_text.json: %s", e)
        _GLOSS_MAP = {}

def _read_video_frames(video_path: str, target_frames: int = 16, target_size=(112,112)):
    """
    Read video and return numpy array shaped (C, T, H, W) as float32 in [0,1].
    This matches the input expected by the r3d model wrapper used elsewhere.
    """
    cap = cv2.VideoCapture(str(video_path))
    frames = []
    success, frame = cap.read()
    while success:
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frames.append(frame)
        success, frame = cap.read()
    cap.release()
    n = len(frames)
    if n == 0:
        # return zeros shaped C,T,H,W
        return np.zeros((3, target_frames, target_size[1], target_size[0]), dtype=np.float32)

    if n >= target_frames:
        idx = np.linspace(0, n - 1, target_frames).astype(int)
        sampled = [frames[i] for i in idx]
    else:
        sampled = frames + [frames[-1]] * (target_frames - n)
        sampled = sampled[:target_frames]

    out = [cv2.resize(f, target_size) for f in sampled]  # list of T x H x W x 3
    arr = np.stack(out, axis=0)  # T,H,W,3
    arr = np.transpose(arr, (3, 0, 1, 2))  # C,T,H,W
    arr = arr.astype(np.float32) / 255.0
    return arr

def translate_to_english(text: str) -> str:
    """
    Detect if text contains Malayalam and translate to English.
    """
    if not text:
        return ""
    
    # Check for Malayalam character range: \u0D00-\u0D7F
    if re.search(r'[\u0D00-\u0D7F]', text):
        try:
            translated = GoogleTranslator(source='auto', target='en').translate(text)
            logger.info("Translated Malayalam '%s' to English '%s'", text, translated)
            return translated
        except Exception as e:
            logger.error("Translation failed: %s", e)
            return text
    return text

def text_to_gloss_and_animation(text: str) -> Dict[str, str]:
    """
    Convert an input free-text to a gloss key and animation key.
    Ensures the "gloss" field is always an English key from our mapping.
    """
    raw_query = (text or "").strip()
    if not raw_query:
        return {"gloss": "HELLO", "animation": "greeting"}

    # Translate if Malayalam
    translated_text = translate_to_english(raw_query)
    query = translated_text.lower()

    # 1. Reverse mapping: If the normalized text is a value in the gloss map,
    # we want to return the English key as the gloss.
    found_gloss = None
    for g, t in _GLOSS_MAP.items():
        if t.strip().lower() == query:
            found_gloss = g
            break

    if found_gloss:
        gloss = found_gloss.upper()
        return {"gloss": gloss, "animation": gloss.lower().replace(" ", "_"), "translated_text": translated_text}

    # 2. Look for direct mapping if they typed English
    for k in _GLOSS_MAP.keys():
        if query == k.lower():
            return {"gloss": k, "animation": k.lower().replace(" ", "_"), "translated_text": translated_text}

    # 3. Fallback: Upper case text as gloss
    gloss = query.upper()
    return {"gloss": gloss, "animation": gloss.lower().replace(" ", "_"), "translated_text": translated_text}

def video_to_gloss_and_text(video_path: str) -> Tuple[str, str, float]:
    """
    Return (gloss, text, confidence).

    - If a real model was loaded successfully, perform inference and return predicted class.
    - Otherwise return a random gloss from available stub classes with confidence 0.0.
    """
    global _MODEL, _CLASSES, _GLOSS_MAP

    # fallback stub when model missing: random choice
    if _MODEL is None:
        gloss = random.choice(_CLASSES) if _CLASSES else "HELLO"
        text = _GLOSS_MAP.get(gloss, "")
        return gloss, text, 0.0

    try:
        arr = _read_video_frames(video_path, target_frames=16, target_size=(112,112))
        tensor = torch.from_numpy(arr).unsqueeze(0).to(_DEVICE)  # [1,3,T,H,W]
        with torch.no_grad():
            logits = _MODEL(tensor)
            probs = torch.softmax(logits, dim=1)
            pred = int(torch.argmax(probs, dim=1).item())
            conf = float(probs[0, pred].cpu().item())
            gloss = _CLASSES[pred] if pred < len(_CLASSES) else "UNKNOWN"
            text = _GLOSS_MAP.get(gloss, "")
            return gloss, text, conf
    except Exception:
        logger.exception("Error during model inference; falling back to stub.")
        gloss = random.choice(_CLASSES) if _CLASSES else "HELLO"
        text = _GLOSS_MAP.get(gloss, "")
        return gloss, text, 0.0
