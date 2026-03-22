# backend/tools/split_train_val.py
"""
Split dataset from data/ISL/train into data/ISL/train and data/ISL/val folders.

Each gloss folder in train will have a fraction of its videos moved to val.
Use this after generating videos from Frames_Word_Level.
"""

import random
from pathlib import Path
import shutil

ROOT = Path("data/ISL")
TRAIN = ROOT / "train"
VAL = ROOT / "val"
VAL_FRACTION = 0.20  # 20% for validation (you can change this to 0.1 or 0.25)

VAL.mkdir(parents=True, exist_ok=True)

# iterate through class folders
for cls in sorted([d for d in TRAIN.iterdir() if d.is_dir()]):
    files = list(cls.glob("*.*"))
    if not files:
        continue
    random.shuffle(files)
    n_val = max(1, int(len(files) * VAL_FRACTION)) if len(files) >= 2 else 0
    val_files = files[:n_val]

    out_dir = VAL / cls.name
    out_dir.mkdir(parents=True, exist_ok=True)

    for f in val_files:
        dest = out_dir / f.name
        try:
            shutil.move(str(f), str(dest))
        except Exception as e:
            print(f"  WARN: could not move {f} -> {dest}: {e}")

    print(f"Class {cls.name:20s} -> moved {len(val_files):3d}/{len(files)+len(val_files):3d} to val")

print("\n✅ Split complete.")
print(f"Train dir: {len(list(TRAIN.glob('*/*')))} files remaining")
print(f"Val dir:   {len(list(VAL.glob('*/*')))} files total")
