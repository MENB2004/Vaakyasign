# backend/tools/make_gloss_map.py
"""
Create/refresh backend/models/gloss_to_text.json from data/ISL/train class folders.

Usage:
  # default: gloss -> same gloss (human-readable placeholder)
  python tools/make_gloss_map.py

  # create empty text values
  python tools/make_gloss_map.py --empty

  # supply a CSV with columns 'gloss' and 'text' to override mappings
  python tools/make_gloss_map.py --mapping-csv "path/to/mapping.csv"

Output:
  backend/models/gloss_to_text.json (UTF-8, pretty-printed)
"""
from pathlib import Path
import argparse
import json
import csv
import sys

def load_csv_mapping(csv_path: Path):
    m = {}
    with csv_path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        # Accept columns named 'gloss' and 'text' (case-insensitive) or first two columns
        header = [h.strip().lower() for h in reader.fieldnames or []]
        gloss_col = None
        text_col = None
        if 'gloss' in header and 'text' in header:
            gloss_col = next(h for h in reader.fieldnames if h.strip().lower() == 'gloss')
            text_col = next(h for h in reader.fieldnames if h.strip().lower() == 'text')
        else:
            # fallback to first two columns
            if len(reader.fieldnames or []) >= 2:
                gloss_col, text_col = reader.fieldnames[0], reader.fieldnames[1]
            else:
                raise ValueError("CSV must have at least two columns (gloss,text) or headers 'gloss','text'")

        for row in reader:
            g = (row.get(gloss_col) or "").strip()
            t = (row.get(text_col) or "").strip()
            if g:
                m[g] = t
    return m

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-root", default="data/ISL/train", help="Root folder containing per-gloss folders")
    parser.add_argument("--out", default="backend/models/gloss_to_text.json", help="Output JSON path")
    parser.add_argument("--empty", action="store_true", help="Create mapping with empty strings as text values")
    parser.add_argument("--mapping-csv", type=str, default=None, help="Optional CSV file with gloss,text to use/override")
    args = parser.parse_args()

    train_root = Path(args.train_root)
    if not train_root.exists() or not train_root.is_dir():
        print(f"ERROR: train root not found: {train_root}", file=sys.stderr)
        sys.exit(1)

    gloss_dirs = sorted([d.name for d in train_root.iterdir() if d.is_dir()])
    if not gloss_dirs:
        print(f"WARNING: no gloss folders found under {train_root}. Output will be empty.", file=sys.stderr)

    # base mapping
    mapping = {}
    for g in gloss_dirs:
        if args.empty:
            mapping[g] = ""
        else:
            mapping[g] = g  # default human-readable same as gloss

    # optionally load CSV overrides and merge
    if args.mapping_csv:
        csv_path = Path(args.mapping_csv)
        if not csv_path.exists():
            print(f"ERROR: mapping CSV not found: {csv_path}", file=sys.stderr)
            sys.exit(1)
        try:
            csv_map = load_csv_mapping(csv_path)
            # overlay CSV values (only for non-empty text; empty text allowed)
            for k, v in csv_map.items():
                mapping[k] = v
            print(f"Loaded {len(csv_map)} mappings from {csv_path}")
        except Exception as e:
            print("ERROR reading mapping CSV:", e, file=sys.stderr)
            sys.exit(1)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {out_path} with {len(mapping)} entries")

if __name__ == "__main__":
    main()
