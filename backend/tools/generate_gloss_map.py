#!/usr/bin/env python3
"""
Generate gloss_to_text.json from either:
 - a model checkpoint containing a "classes" entry, or
 - dataset folders under data/ISL/{train,val}.

The script will:
 - try checkpoint first (backend/models/isl_r3d.pth)
 - else scan data/ISL train/val folders for class subfolders
 - produce a mapping gloss -> readable English text (best-effort)
 - backup existing backend/models/gloss_to_text.json to backend/models/backups/
 - write new JSON and optional CSV for translators.

Usage:
    python backend/tools/generate_gloss_map.py
    python backend/tools/generate_gloss_map.py --out backend/models/gloss_to_text.json
    python backend/tools/generate_gloss_map.py --csv-for-translators
"""
import json
from pathlib import Path
from datetime import datetime
import argparse
import shutil
import csv
import re

try:
    import torch
except Exception:
    torch = None

BASE = Path(__file__).resolve().parent.parent  # backend/
CHECKPOINT = BASE / "models" / "isl_r3d.pth"
GLOSS_JSON = BASE / "models" / "gloss_to_text.json"
BACKUP_DIR = BASE / "models" / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)
DATA_ROOT = Path("data/ISL")  # relative to repo root (adjust if needed)

def humanize_gloss(gloss: str) -> str:
    """
    Turn a token like HELLO_WORLD, hello_world, HelloWorld into a readable label:
    - replace underscores with spaces
    - split camel case
    - lower-case then capitalize first letter (except acronyms)
    Examples:
      THANK_YOU -> Thank you
      INTRO -> Intro
      HELLO_WORLD -> Hello world
      helloWorld -> Hello world
    """
    if not isinstance(gloss, str):
        return str(gloss)
    s = gloss.strip()
    # if all uppercase and contains underscores, lowercase then title
    if "_" in s:
        s2 = s.replace("_", " ").lower()
    else:
        # split camel case: HelloWorld -> Hello World
        s2 = re.sub(r"([a-z])([A-Z])", r"\1 \2", s).lower()
    # collapse multiple spaces
    s2 = re.sub(r"\s+", " ", s2).strip()
    # return with basic capitalization
    return s2.capitalize()

def load_classes_from_checkpoint(path: Path):
    if not path.exists() or torch is None:
        return None
    try:
        ckpt = torch.load(str(path), map_location="cpu")
    except Exception as e:
        print("Warning: failed to load checkpoint:", e)
        return None
    # try to read "classes"
    if isinstance(ckpt, dict):
        classes = ckpt.get("classes") or ckpt.get("class_names") or ckpt.get("labels")
        if classes and isinstance(classes, (list, tuple)):
            return list(classes)
        # maybe nested model_state only saved; no classes
    return None

def load_classes_from_dataset(data_root: Path):
    found = set()
    # look for train/val subfolders
    for split in ("train", "val"):
        root = data_root / split
        if not root.exists():
            continue
        for d in root.iterdir():
            if d.is_dir():
                found.add(d.name)
    # fallback: also scan top-level directories with subfolders
    if not found and data_root.exists():
        for d in data_root.iterdir():
            if d.is_dir():
                # maybe folder structure different: look for subdirs inside
                for sub in d.iterdir():
                    if sub.is_dir():
                        found.add(sub.name)
    return sorted(found)

def backup_existing(target: Path):
    if target.exists():
        ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        dst = BACKUP_DIR / f"{target.name}.{ts}.bak"
        shutil.copy2(target, dst)
        print("Backed up existing", target, "->", dst)

def write_json(mapping: dict, target: Path):
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(target)
    print("Wrote", target, "(%d entries)" % len(mapping))

def write_csv_for_translators(mapping: dict, csv_path: Path):
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["gloss", "english_text", "translation"])
        for k, v in mapping.items():
            w.writerow([k, v, ""])
    print("Wrote translator CSV:", csv_path)

def main(args):
    classes = None
    # 1) Try checkpoint
    if args.checkpoint and CHECKPOINT.exists():
        classes = load_classes_from_checkpoint(CHECKPOINT)
        if classes:
            print("Loaded %d classes from checkpoint %s" % (len(classes), CHECKPOINT))
    # 2) Try user-specified checkpoint
    if classes is None and args.checkpoint_path:
        cp = Path(args.checkpoint_path)
        classes = load_classes_from_checkpoint(cp)
        if classes:
            print("Loaded %d classes from checkpoint %s" % (len(classes), cp))

    # 3) If not found, scan dataset
    if classes is None:
        ds = load_classes_from_dataset(DATA_ROOT)
        if ds:
            classes = ds
            print("Discovered %d classes from dataset under %s" % (len(classes), DATA_ROOT))
        else:
            print("No classes found in checkpoint or dataset")
            classes = []

    # Build mapping
    mapping = {}
    for g in classes:
        mapping[g] = humanize_gloss(g)

    # Optionally sort mapping by key
    mapping = {k: mapping[k] for k in sorted(mapping.keys())}

    # Backup existing and write
    out = Path(args.out) if args.out else GLOSS_JSON
    backup_existing(out)
    write_json(mapping, out)

    if args.csv_for_translators:
        csv_path = out.with_suffix(".csv")
        write_csv_for_translators(mapping, csv_path)

    print("Done.")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--checkpoint", action="store_true", default=True, help="Try backend/models/isl_r3d.pth")
    p.add_argument("--checkpoint-path", type=str, help="Custom checkpoint path")
    p.add_argument("--out", type=str, help="Output gloss_to_text.json path (default backend/models/gloss_to_text.json)")
    p.add_argument("--csv-for-translators", action="store_true", help="Emit CSV for translators next to JSON")
    args = p.parse_args()
    main(args)
