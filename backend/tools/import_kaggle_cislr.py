# backend/tools/import_kaggle_cislr.py
import csv
from pathlib import Path
import shutil
import argparse
from collections import defaultdict

def import_csv(csv_path, media_root, out_root, uid_col="filename", gloss_col="gloss", val_fraction=0.2):
    csv_path = Path(csv_path)
    media_root = Path(media_root)
    out_root = Path(out_root)
    out_train = out_root / "train"
    out_val = out_root / "val"
    out_train.mkdir(parents=True, exist_ok=True)
    out_val.mkdir(parents=True, exist_ok=True)

    groups = defaultdict(list)
    with csv_path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            uid = (r.get(uid_col) or "").strip()
            gloss = (r.get(gloss_col) or r.get("label") or "").strip()
            if not uid or not gloss:
                continue
            groups[gloss].append(uid)

    print("Found %d glosses" % len(groups))
    for gloss, uids in groups.items():
        out_train_cls = out_train / gloss
        out_val_cls = out_val / gloss
        out_train_cls.mkdir(parents=True, exist_ok=True)
        out_val_cls.mkdir(parents=True, exist_ok=True)
        n = len(uids)
        split = int(n * (1 - val_fraction))
        if split < 1 and n > 1:
            split = n - 1
        idx = 1
        for i, uid in enumerate(uids):
            found = None
            # try common extensions
            for ext in [".mp4", ".webm", ".mov", ".avi", ".mkv"]:
                f = media_root / (uid if uid.endswith(ext) else (uid + ext))
                if f.exists():
                    found = f
                    break
            # fallback rglob search
            if not found:
                for p in media_root.rglob("*"):
                    if p.is_file() and uid in p.name:
                        found = p
                        break
            if not found:
                print("WARNING: not found:", uid)
                continue
            dest = out_train_cls if i < split else out_val_cls
            shutil.copy2(found, dest / f"{gloss.lower().replace(' ','_')}_{idx:04d}{found.suffix}")
            idx += 1
        print(f"Copied {idx-1} items for {gloss}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="CSV metadata path (filename->gloss mapping)")
    parser.add_argument("--media-root", required=True, help="where raw video files are present (Kaggle download folder)")
    parser.add_argument("--out-root", default="data/ISL")
    parser.add_argument("--uid-col", default="filename", help="CSV column that points to media uid/filename")
    parser.add_argument("--gloss-col", default="gloss", help="CSV column for gloss label")
    parser.add_argument("--val-fraction", type=float, default=0.2)
    args = parser.parse_args()
    import_csv(args.csv, args.media_root, args.out_root, args.uid_col, args.gloss_col, args.val_fraction)
