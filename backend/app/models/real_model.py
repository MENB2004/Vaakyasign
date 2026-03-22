from pathlib import Path
import json
import logging
from typing import Tuple, Optional, List, Dict
from collections import Counter

import numpy as np
import torch
import torch.nn as nn
from torchvision.models.video import r3d_18
import cv2

logger = logging.getLogger(__name__)

# ------------------------------------------------------------
# Paths
# ------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/
MODEL_PATH = BASE_DIR / "models" / "vakyasign_subset_v1.pth"
GLOSS_MAP_PATH = BASE_DIR / "models" / "gloss_to_text.json"

_device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
_model: Optional[nn.Module] = None
_classes: List[str] = []
_gloss_to_text: Dict[str, str] = {}

_DEFAULT_FRAMES = 16
_DEFAULT_SIZE = (112, 112)

# ------------------------------------------------------------
# Model builder
# ------------------------------------------------------------
def _build_model(num_classes: int) -> nn.Module:
    model = r3d_18(weights=None)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model

# ------------------------------------------------------------
# Read video frames
# ------------------------------------------------------------
def _read_video_frames(video_path: str, target_frames=_DEFAULT_FRAMES, size=_DEFAULT_SIZE):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return np.zeros((target_frames, size[1], size[0], 3), dtype=np.uint8)

    frames = []
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = cv2.resize(frame, size)
        frames.append(frame)
    cap.release()

    if not frames:
        return np.zeros((target_frames, size[1], size[0], 3), dtype=np.uint8)

    if len(frames) >= target_frames:
        idx = np.linspace(0, len(frames) - 1, target_frames).astype(int)
        frames = [frames[i] for i in idx]
    else:
        frames += [frames[-1]] * (target_frames - len(frames))

    return np.stack(frames, axis=0)

# ------------------------------------------------------------
# Sliding window
# ------------------------------------------------------------
def _frames_to_windows(frames, window, stride):
    n = len(frames)
    if n == 0:
        return [], []

    starts = list(range(0, max(1, n - window + 1), stride))
    if starts[-1] != n - window:
        starts.append(max(0, n - window))

    windows = []
    for s in starts:
        clip = frames[s:s + window]
        if len(clip) < window:
            clip += [clip[-1]] * (window - len(clip))

        arr = np.stack(clip, axis=0).astype(np.float32) / 255.0
        arr = np.transpose(arr, (3, 0, 1, 2))  # C,T,H,W
        windows.append(arr)

    return windows, starts

# ------------------------------------------------------------
# Initialize model
# ------------------------------------------------------------
def initialize_models(model_path: str | Path | None = None):
    global _model, _classes, _gloss_to_text

    mp = Path(model_path) if model_path else MODEL_PATH
    ckpt = torch.load(mp, map_location=_device)

    _classes = ckpt["classes"]
    _model = _build_model(len(_classes))
    _model.load_state_dict(ckpt["model_state"])
    _model.to(_device)
    print("Using device:", _device)
    if torch.cuda.is_available():
        print("GPU Name:", torch.cuda.get_device_name(0))

    _model.eval()

    if GLOSS_MAP_PATH.exists():
        with open(GLOSS_MAP_PATH, "r", encoding="utf-8") as f:
            _gloss_to_text = json.load(f)
            logger.info("Loaded gloss_to_text.json with %d entries", len(_gloss_to_text))

    logger.info("Loaded model with %d classes", len(_classes))

# ------------------------------------------------------------
# Word-level inference
# ------------------------------------------------------------
def video_to_gloss_and_text(video_path: str) -> Tuple[str, str, float]:
    arr = _read_video_frames(video_path)
    arr = np.transpose(arr.astype(np.float32) / 255.0, (3, 0, 1, 2))
    tensor = torch.from_numpy(arr).unsqueeze(0).to(_device)

    with torch.no_grad():
        prob = torch.softmax(_model(tensor), dim=1)[0]
        idx = int(prob.argmax())
        conf = float(prob[idx])

    gloss = _classes[idx]
    # Try direct match, then uppercase match
    text = _gloss_to_text.get(gloss, _gloss_to_text.get(gloss.upper(), gloss))
    return gloss.upper(), text, conf

# ------------------------------------------------------------
# Sentence-level inference
# ------------------------------------------------------------
def video_to_gloss_sequence(video_path: str, window=16, stride=12):
    cap = cv2.VideoCapture(video_path)
    frames = []
    while True:
        ret, f = cap.read()
        if not ret:
            break
        f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
        f = cv2.resize(f, _DEFAULT_SIZE)
        frames.append(f)
    cap.release()

    return _infer_sentence_from_frames(frames, window, stride, video_path)

# ------------------------------------------------------------
# Core sentence logic
# ------------------------------------------------------------
def _infer_sentence_from_frames(frames, window, stride, video_path=None):
    windows, starts = _frames_to_windows(frames, window, stride)

    landmarks = None
    if video_path:
        lm_path = Path(video_path).with_suffix(".npy")
        if lm_path.exists():
            landmarks = np.load(lm_path)

    preds = []

    with torch.no_grad():
        for i, w in enumerate(windows):
            if landmarks is not None:
                s, e = starts[i], min(starts[i] + window, len(landmarks))
                lm_win = landmarks[s:e]
                if len(lm_win) and (lm_win[:, :126] != 0).any(axis=1).mean() < 0.25:
                    continue

            t = torch.from_numpy(w).unsqueeze(0).to(_device)
            prob = torch.softmax(_model(t), dim=1)[0]
            idx = int(prob.argmax())
            if float(prob[idx]) >= 0.35:
                preds.append(_classes[idx])

    # FIX 3: fallback
    if not preds:
        for w in windows:
            t = torch.from_numpy(w).unsqueeze(0).to(_device)
            preds.append(_classes[int(torch.softmax(_model(t), dim=1)[0].argmax())])

    # FIX 4: simple collapse
    gloss_seq = []
    for g in preds:
        gu = g.upper()
        if not gloss_seq or gu != gloss_seq[-1]:
            gloss_seq.append(gu)

    text_seq = [_gloss_to_text.get(g, g) for g in gloss_seq]

    return {
        "segments": [{"gloss": g, "text": _gloss_to_text.get(g, g)} for g in gloss_seq],
        "gloss_sequence": gloss_seq,
        "text_sequence": text_seq,
        "transcript": " ".join(text_seq),
    }
