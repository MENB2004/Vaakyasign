# backend/download_cislr.py
"""
Robust downloader for CISLR (or similar HF datasets).

Usage:
  python download_cislr.py --max-classes 5 --max-per-class 10

This script will:
 - detect available splits and pick one,
 - auto-detect the video column and label column,
 - download a small subset and place into data/ISL/train/<LABEL>/ and data/ISL/val/<LABEL>/
"""

from datasets import load_dataset
from pathlib import Path
import random
import argparse
import sys
import math

OUT_ROOT = Path("data/ISL")

def detect_video_and_label_columns(dataset_split, sample_size=200):
    cols = dataset_split.column_names
    print("Columns in split:", cols)

    # 1) video column heuristics: prefer column with name containing 'video'
    video_col = None
    for c in cols:
        if "video" in c.lower() or "frame" in c.lower() or "image" in c.lower():
            video_col = c
            break

    # if none, try to inspect the first few entries for a dict with 'bytes' or 'path' keys
    if not video_col:
        for c in cols:
            try:
                v = dataset_split[c][0]
                # check for dict with bytes or path keys
                if isinstance(v, dict) and ("bytes" in v or "path" in v or "array" in v):
                    video_col = c
                    break
            except Exception:
                continue

    # 2) label column heuristics: common names
    label_candidates = ["label", "labels", "class", "word", "gloss", "text"]
    label_col = None
    for cand in label_candidates:
        if cand in cols:
            label_col = cand
            break

    # If still not found, find a column with low cardinality (few unique values) - good for labels
    if not label_col:
        # sample up to sample_size items to estimate cardinality per column
        sample_n = min(len(dataset_split), sample_size)
        sampled = dataset_split.select(range(sample_n))
        best = None
        best_card = None
        for c in cols:
            # skip likely video column
            if c == video_col:
                continue
            try:
                vals = sampled[c]
            except Exception:
                continue
            # count unique values
            uniq = set()
            for v in vals:
                # only simple types (str/int/bool)
                if isinstance(v, (str, int, float, bool)):
                    uniq.add(v)
                else:
                    # ignore complex types for label inference
                    uniq.add("complex_type")
            card = len(uniq)
            # prefer small cardinality but >1
            if card > 1 and (best is None or card < best_card):
                best = c
                best_card = card
        if best:
            label_col = best

    return video_col, label_col

def main(max_classes=5, max_per_class=10, val_fraction=0.2, dataset_name="Exploration-Lab/CISLR"):
    print("Loading dataset:", dataset_name)
    ds = load_dataset(dataset_name)
    print("Available splits:", list(ds.keys()))

    # choose split
    preferred = ["train", "validation", "val", "test"]
    split_name = None
    for p in preferred:
        if p in ds:
            split_name = p
            break
    if split_name is None:
        split_name = list(ds.keys())[0]
    print("Using split:", split_name)
    split = ds[split_name]
    print("Split length:", len(split))

    # auto-detect video and label columns
    video_col, label_col = detect_video_and_label_columns(split)
    if not video_col:
        print("ERROR: Could not auto-detect video column. Columns:", split.column_names)
        print("Please inspect the dataset and update the script to point to the correct column.")
        sys.exit(1)
    if not label_col:
        print("WARNING: Could not auto-detect label column. The script will attempt to use 'label' fallback but may fail.")
        # try fallback to first non-video primitive column
        for c in split.column_names:
            if c == video_col:
                continue
            # try to see if entries are primitive
            try:
                v = split[c][0]
                if isinstance(v, (str, int, float, bool)):
                    label_col = c
                    break
            except Exception:
                continue
        if not label_col:
            print("No suitable label column found. Exiting.")
            sys.exit(1)

    print("Detected video column:", video_col)
    print("Detected label column:", label_col)

    # build index of examples per label id/value
    examples_by_label = {}
    label_name_map = {}  # for int->name if feature provides names
    # iterate through dataset once, but we can limit to first N for speed if huge
    for i, ex in enumerate(split):
        try:
            lbl = ex[label_col]
        except Exception:
            continue
        # normalize label key for dict/list cases (take first)
        if isinstance(lbl, (list, tuple)):
            lbl_key = lbl[0]
        else:
            lbl_key = lbl
        examples_by_label.setdefault(lbl_key, []).append((i, ex))

    if not examples_by_label:
        print("No examples grouped by label found. Exiting.")
        sys.exit(1)

    label_ids = list(examples_by_label.keys())
    print("Found label keys count:", len(label_ids))

    # choose subset of labels
    if max_classes and max_classes < len(label_ids):
        chosen = random.sample(label_ids, max_classes)
    else:
        chosen = label_ids

    print("Chosen label keys (sample):", chosen[:10])

    # Save samples for each chosen label
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    counts = {}
    for lbl in chosen:
        items = examples_by_label[lbl]
        random.shuffle(items)
        save_count = min(max_per_class, len(items))
        val_count = max(1, math.floor(save_count * val_fraction)) if save_count > 1 else 0
        train_count = save_count - val_count

        # determine folder name for label
        # if label is integer and dataset has feature names, try to map; else use str(lbl)
        folder_name = str(lbl).replace(" ", "_")
        # sanitize
        folder_name = "".join(ch for ch in folder_name if ch.isalnum() or ch in ("_", "-")).strip()
        if not folder_name:
            folder_name = f"label_{lbl}"

        idx = 1
        # save train
        for j in range(train_count):
            _, ex = items[j]
            video_obj = ex[video_col]
            # video bytes may be nested dict: { 'bytes': b'...' } or { 'path': '...' }
            bytes_data = None
            if isinstance(video_obj, dict):
                if "bytes" in video_obj:
                    bytes_data = video_obj["bytes"]
                elif "path" in video_obj:
                    # load path from hf cache
                    path_val = video_obj["path"]
                    try:
                        with open(path_val, "rb") as fh:
                            bytes_data = fh.read()
                    except Exception:
                        bytes_data = None
                elif "array" in video_obj:
                    # fallback: can't write array directly
                    bytes_data = None
            elif isinstance(video_obj, (bytes, bytearray)):
                bytes_data = bytes(video_obj)
            else:
                bytes_data = None

            out_dir = OUT_ROOT / "train" / folder_name
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"{folder_name}_{idx:04d}.mp4"
            if bytes_data:
                with open(out_path, "wb") as fh:
                    fh.write(bytes_data)
            else:
                # If we can't extract bytes, try to serialize via dataset's feature (may raise)
                try:
                    # try to save via the 'video' object's internal content if it supports to_bytes
                    with open(out_path, "wb") as fh:
                        fh.write(video_obj["bytes"])
                except Exception:
                    print(f"Warning: couldn't write video for label {lbl} index {idx}")
            idx += 1

        # save val
        for j in range(train_count, train_count + val_count):
            _, ex = items[j]
            video_obj = ex[video_col]
            bytes_data = None
            if isinstance(video_obj, dict):
                if "bytes" in video_obj:
                    bytes_data = video_obj["bytes"]
                elif "path" in video_obj:
                    try:
                        with open(video_obj["path"], "rb") as fh:
                            bytes_data = fh.read()
                    except Exception:
                        bytes_data = None
            elif isinstance(video_obj, (bytes, bytearray)):
                bytes_data = bytes(video_obj)
            out_dir = OUT_ROOT / "val" / folder_name
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"{folder_name}_{idx:04d}.mp4"
            if bytes_data:
                with open(out_path, "wb") as fh:
                    fh.write(bytes_data)
            else:
                try:
                    with open(out_path, "wb") as fh:
                        fh.write(video_obj["bytes"])
                except Exception:
                    print(f"Warning: couldn't write val video for label {lbl} index {idx}")
            idx += 1

        counts[folder_name] = save_count

    print("Saved counts per class:")
    for k,v in counts.items():
        print(f"  {k}: {v}")
    print("Done. Data written to", OUT_ROOT.resolve())

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default="Exploration-Lab/CISLR")
    parser.add_argument("--max-classes", type=int, default=5, help="How many gloss classes to download")
    parser.add_argument("--max-per-class", type=int, default=10, help="Max videos per class")
    parser.add_argument("--val-fraction", type=float, default=0.2, help="Fraction to use for val split")
    args = parser.parse_args()
    main(max_classes=args.max_classes, max_per_class=args.max_per_class, val_fraction=args.val_fraction, dataset_name=args.dataset)
