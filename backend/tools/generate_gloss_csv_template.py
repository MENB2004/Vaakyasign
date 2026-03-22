# backend/tools/generate_gloss_csv_template.py
"""
Generate a gloss->text CSV template from classes found in data/ISL/train.

Usage:
  python tools/generate_gloss_csv_template.py
  python tools/generate_gloss_csv_template.py --out "C:/Users/you/Desktop/my_gloss_map.csv"
  python tools/generate_gloss_csv_template.py --limit 100

Output:
  CSV with header 'gloss,text' and empty text values for you to fill.
"""
from pathlib import Path
import argparse
import csv
import sys

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-root", default="data/ISL/train", help="Root folder with per-gloss folders")
    parser.add_argument("--out", default="backend/tmp/gloss_map_template.csv", help="Output CSV path (create parent dir if missing)")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of glosses (0 = all)")
    args = parser.parse_args()

    train_root = Path(args.train_root)
    if not train_root.exists() or not train_root.is_dir():
        print(f"ERROR: train root not found: {train_root}", file=sys.stderr)
        sys.exit(1)

    gloss_dirs = sorted([d.name for d in train_root.iterdir() if d.is_dir()])
    if args.limit and args.limit > 0:
        gloss_dirs = gloss_dirs[:args.limit]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["gloss", "text"])
        for g in gloss_dirs:
            writer.writerow([g, ""])
    print(f"Wrote {len(gloss_dirs)} rows to {out_path.resolve()}")

if __name__ == "__main__":
    main()
