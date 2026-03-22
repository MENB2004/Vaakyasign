# backend/train/dataset.py
import os
import random
from pathlib import Path
from typing import List
import cv2
import torch
from torch.utils.data import Dataset
import numpy as np

def read_video_frames(video_path: Path, target_frames: int = 16, target_size=(112,112)):
    """Read video and sample `target_frames` frames uniformly. Returns numpy array (C,H,W,frames)."""
    cap = cv2.VideoCapture(str(video_path))
    frames = []
    success, frame = cap.read()
    while success:
        # BGR -> RGB
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frames.append(frame)
        success, frame = cap.read()
    cap.release()
    n = len(frames)
    if n == 0:
        # return zeros
        arr = np.zeros((target_frames, target_size[1], target_size[0], 3), dtype=np.uint8)
        return arr

    # sample indices uniformly
    if n >= target_frames:
        idx = np.linspace(0, n-1, target_frames).astype(int)
        sampled = [frames[i] for i in idx]
    else:
        # if too short, loop frames
        sampled = frames + [frames[-1]] * (target_frames - n)
        sampled = sampled[:target_frames]

    # resize
    out = [cv2.resize(f, target_size) for f in sampled]
    arr = np.stack(out, axis=0)  # T,H,W,3
    return arr

class ISLVideoDataset(Dataset):
    def __init__(self, root_dir: str, classes: List[str]=None, split="train",
                 frames=16, transform=None, target_size=(112,112)):
        self.root = Path(root_dir) / split
        self.frames = frames
        self.transform = transform
        self.target_size = target_size

        # build samples list
        self.samples = []  # (video_path, label_index)
        if classes is None:
            classes = sorted([d.name for d in self.root.iterdir() if d.is_dir()])
        self.classes = classes
        self.class_to_idx = {c:i for i,c in enumerate(self.classes)}
        for c in self.classes:
            folder = self.root / c
            if not folder.exists(): continue
            for f in folder.iterdir():
                if f.suffix.lower() in [".mp4", ".webm", ".mov", ".avi", ".mkv"]:
                    self.samples.append((str(f), self.class_to_idx[c]))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        path, label = self.samples[idx]
        arr = read_video_frames(Path(path), self.frames, self.target_size)  # T,H,W,3
        # convert to C x T x H x W (torch expected)
        arr = np.transpose(arr, (3,0,1,2))  # 3,T,H,W
        arr = arr.astype(np.float32) / 255.0
        # apply any simple normalization/transform
        if self.transform is not None:
            arr = self.transform(torch.from_numpy(arr))
        else:
            arr = torch.from_numpy(arr)
        return arr, label
