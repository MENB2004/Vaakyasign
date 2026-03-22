# backend/tools/update_gloss_map.py
import json
from pathlib import Path
from datetime import datetime
import argparse
import shutil
import csv

BASE = Path(__file__).resolve().parent.parent  # backend/
GLOSS_FILE = BASE / "models" / "gloss_to_text.json"
BACKUP_DIR = BASE / "models" / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

def load_current():
    if not GLOSS_FILE.exists():
        return {}
    return json.loads(GLOSS_FILE.read_text(encoding="utf-8"))

def backup_current():
    if GLOSS_FILE.exists():
        ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        dst = BACKUP_DIR / f"gloss_to_text.{ts}.json"
        shutil.copy2(GLOSS_FILE, dst)
        print("Backup written to", dst)

def merge_from_json(new_json_path: Path):
    new = json.loads(new_json_path.read_text(encoding="utf-8"))
    return merge_dicts(new)

def merge_from_csv(csv_path: Path, key_col="gloss", text_col="text"):
    out = {}
    with csv_path.open(newline="", encoding="utf-8") as fh:
        r = csv.DictReader(fh)
        for row in r:
            k = (row.get(key_col) or "").strip()
            v = (row.get(text_col) or "").strip()
            if k:
                out[k] = v
    return merge_dicts(out)

def merge_dicts(new_map: dict):
    current = load_current()
    merged = dict(current)
    merged.update(new_map)  # new entries overwrite existing keys
    return merged

def atomically_write(mapping: dict):
    tmp = GLOSS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(GLOSS_FILE)
    print("Wrote merged gloss_to_text to", GLOSS_FILE)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", type=Path, help="JSON file with new mappings")
    parser.add_argument("--csv", type=Path, help="CSV file with new mappings (columns: gloss,text)")
    parser.add_argument("--backup", action="store_true", help="Create a backup first")
    args = parser.parse_args()

    if not (args.json or args.csv):
        parser.error("Provide --json or --csv")

    if args.backup:
        backup_current()

    if args.json:
        merged = merge_from_json(args.json)
    else:
        merged = merge_from_csv(args.csv)

    # Basic validation: keys and values are strings
    invalid = [k for k,v in merged.items() if not isinstance(k, str) or not isinstance(v, str)]
    if invalid:
        raise SystemExit(f"Invalid entries found: {invalid}")

    atomically_write(merged)
    print("Done.")

if __name__ == "__main__":
    main()
