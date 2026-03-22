#!/usr/bin/env python3
"""
tools/frames_to_videos.py

Convert frame-level directories into short mp4 videos suitable for training/testing.

Usage examples (run from backend/):
  python tools/frames_to_videos.py --src "C:/.../Frames_Word_Level" --out data/ISL --fps 25 --val-frac 0.2
  python tools/frames_to_videos.py --src Frames_Word_Level --out data/ISL --fps auto --gen-gloss-csv

Features:
 - handles per-clip subfolders (CLASS/clip_0001/frame001.jpg ...)
 - handles class folders that are flat (CLASS/frame001.jpg ...) -> treated as single clip
 - writes train/ and val/ under --out
 - can generate gloss_map.csv from models/gloss_to_text.json (if present) or from class names
 - skip clips with too few frames (--min-frames)
 - overwrite existing outputs with --overwrite
"""
from pathlib import Path
import argparse
import random
import shutil
import json
import sys
import logging
import cv2
import tempfile
import os

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("frames_to_videos")

# Default FOURCC for mp4 on many platforms
FOURCC = cv2.VideoWriter_fourcc(*"mp4v")


def list_image_files(folder: Path):
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}
    files = [p for p in sorted(folder.iterdir(), key=lambda p: p.name) if p.is_file() and p.suffix.lower() in exts]
    return files


def try_read_fps_from_file(clip_folder: Path):
    """
    Attempt to read fps from a sidecar file inside the clip folder:
    - fps.txt containing a single number
    - timestamps.txt with one timestamp per frame (will estimate median delta)
    Returns fps (float) or None
    """
    try:
        f = clip_folder / "fps.txt"
        if f.exists():
            text = f.read_text(encoding="utf-8").strip()
            if text:
                return float(text)
    except Exception:
        pass

    try:
        tsf = clip_folder / "timestamps.txt"
        if tsf.exists():
            lines = [l.strip() for l in tsf.read_text(encoding="utf-8").splitlines() if l.strip()]
            if len(lines) >= 2:
                times = [float(x) for x in lines]
                deltas = [t2 - t1 for t1, t2 in zip(times, times[1:]) if (t2 - t1) > 0]
                if deltas:
                    avg_dt = sum(deltas) / len(deltas)
                    if avg_dt > 0:
                        return 1.0 / avg_dt
    except Exception:
        pass
    return None


def images_to_video(frame_paths, out_path: Path, fps: float, frame_size=None, overwrite=False):
    """
    Create mp4 from list of image Paths. Returns True on success.
    Writes to a temporary file first then renames into place (atomic-ish).
    """
    if len(frame_paths) == 0:
        logger.warning("No frames provided for %s", out_path)
        return False

    # read first readable frame to get size if not provided
    first_img = None
    first_idx = None
    for idx, p in enumerate(frame_paths):
        img = cv2.imread(str(p))
        if img is not None:
            first_img = img
            first_idx = idx
            break
    if first_img is None:
        logger.error("Failed to read any frames for %s (skipping)", out_path)
        return False

    h, w = first_img.shape[:2]
    if frame_size:
        w, h = frame_size

    out_path.parent.mkdir(parents=True, exist_ok=True)

    # If exists and not overwrite -> skip
    if out_path.exists() and not overwrite:
        logger.info("Skipping existing file (use --overwrite to force): %s", out_path)
        return True

    # temp file in same dir to avoid cross-filesystem rename issues
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".mp4", dir=str(out_path.parent))
    os.close(tmp_fd)
    try:
        vw = cv2.VideoWriter(tmp_path, FOURCC, float(fps), (w, h))
        if not vw.isOpened():
            logger.error("VideoWriter could not open output %s", out_path)
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            return False

        # write frames from first readable index onward
        for p in frame_paths[first_idx:]:
            img = cv2.imread(str(p))
            if img is None:
                logger.warning("Skipping unreadable frame %s", p)
                continue
            if (img.shape[1], img.shape[0]) != (w, h):
                img = cv2.resize(img, (w, h))
            vw.write(img)
        vw.release()

        # ensure file has size and at least 1 frame (heuristic: filesize > small threshold)
        if Path(tmp_path).stat().st_size < 1024:
            logger.error("Output seems empty (tiny file) for %s", out_path)
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            return False

        # move tmp into place
        if out_path.exists():
            try:
                out_path.unlink()
            except Exception:
                pass
        Path(tmp_path).replace(out_path)
        return True
    except Exception as e:
        logger.exception("Failed to write video %s: %s", out_path, e)
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        return False


def find_clips_in_class(class_dir: Path):
    """
    Return list of clip folders (Path). If class_dir directly contains many images,
    treat it as a single clip. If class_dir contains subfolders, return subfolders that contain images.
    """
    # first: check for direct images in class_dir
    direct_images = list_image_files(class_dir)
    if direct_images:
        return [class_dir]

    # else, check immediate subfolders that contain images
    clip_dirs = []
    for child in sorted(class_dir.iterdir(), key=lambda p: p.name):
        if child.is_dir():
            if list_image_files(child):
                clip_dirs.append(child)
            else:
                # support depth-one nested structure: class/seq/frames/...
                # look one level deeper
                for sub in child.iterdir():
                    if sub.is_dir() and list_image_files(sub):
                        clip_dirs.append(sub)
    return sorted(clip_dirs)


def build_videos(src: Path, out_root: Path, fps_arg, val_frac=0.2, seed=1337, dry_run=False, min_frames=2, overwrite=False):
    """
    Main conversion driver.
    fps_arg: either number (float/int) or 'auto' to try per-clip detection then fallback to default_fps.
    """
    default_fps = 25.0
    out_root = out_root.resolve()
    train_root = out_root / "train"
    val_root = out_root / "val"

    if not src.exists() or not src.is_dir():
        raise SystemExit(f"Source path not found: {src}")

    class_dirs = sorted([d for d in src.iterdir() if d.is_dir()], key=lambda p: p.name)
    if not class_dirs:
        raise SystemExit(f"No class subfolders found in source: {src}")

    random.seed(seed)
    summary = {"classes": 0, "clips_total": 0, "written": 0, "skipped": 0}

    for cls in class_dirs:
        cls_name = cls.name
        clips = find_clips_in_class(cls)
        if not clips:
            logger.warning("No clips (or images) found in class %s — skipping", cls_name)
            continue
        summary["classes"] += 1

        # Shuffle and split per-class
        random.shuffle(clips)
        n_val = int(len(clips) * val_frac)
        if n_val == 0 and len(clips) > 1 and val_frac > 0:
            n_val = 1
        val_clips = set(clips[:n_val])
        train_clips = [c for c in clips if c not in val_clips]

        def write_clip_list(clip_list, target_root):
            nonlocal summary
            for idx, clip in enumerate(clip_list, start=1):
                frame_files = list_image_files(clip)
                if not frame_files:
                    logger.warning("Clip %s contains no image frames — skipping", clip)
                    summary["skipped"] += 1
                    continue

                if len(frame_files) < min_frames:
                    logger.warning("Clip %s has only %d frames (< %d) — skipping", clip, len(frame_files), min_frames)
                    summary["skipped"] += 1
                    continue

                # attempt fps detection if requested
                fps = None
                if str(fps_arg).lower() == "auto":
                    fps = try_read_fps_from_file(clip) or try_read_fps_from_file(clip.parent) or default_fps
                else:
                    try:
                        fps = float(fps_arg)
                    except Exception:
                        fps = default_fps

                # choose output name: <class>_<4-digit index>.mp4
                safe_name = cls_name.lower().replace(" ", "_")
                out_dir = target_root / cls_name
                out_dir.mkdir(parents=True, exist_ok=True)
                out_filename = f"{safe_name}_{idx:04d}.mp4"
                out_path = out_dir / out_filename

                if dry_run:
                    logger.info("[dry] would write %s (frames=%d fps=%.2f)", out_path, len(frame_files), fps)
                    summary["written"] += 1
                    continue

                ok = images_to_video(frame_files, out_path, fps, overwrite=overwrite)
                if ok:
                    summary["written"] += 1
                    logger.debug("Wrote %s (frames=%d fps=%.2f)", out_path, len(frame_files), fps)
                else:
                    summary["skipped"] += 1

        # write train & val
        write_clip_list(train_clips, train_root)
        write_clip_list(list(val_clips), val_root)
        summary["clips_total"] += len(clips)

    return summary


def gen_gloss_csv(out_root: Path, models_gloss_json: Path = None):
    """
    Generate gloss_map.csv under out_root listing gloss,text
    If models_gloss_json exists, use it to map; otherwise use class names found under out_root/train.
    """
    out_root = out_root.resolve()
    csv_path = out_root / "gloss_map.csv"
    mapping = {}
    if models_gloss_json and models_gloss_json.exists():
        try:
            mapping = json.loads(models_gloss_json.read_text(encoding="utf-8"))
        except Exception:
            logger.exception("Failed to parse %s; falling back to classes-only CSV", models_gloss_json)
            mapping = {}

    if not mapping:
        # collect class names from train folder
        train_root = out_root / "train"
        if train_root.exists():
            classes = sorted([d.name for d in train_root.iterdir() if d.is_dir()])
        else:
            classes = []
        for c in classes:
            mapping[c] = mapping.get(c, c)

    # write CSV
    import csv
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["gloss", "text"])
        for k, v in sorted(mapping.items()):
            writer.writerow([k, v])
    return csv_path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert frame folders to mp4 videos and optionally generate gloss CSV")
    parser.add_argument("--src", required=True, type=Path, help="Source root containing class subfolders of frames")
    parser.add_argument("--out", required=True, type=Path, help="Output root (will create train/ and val/ inside)")
    parser.add_argument("--fps", default="25", help="FPS for output videos, or 'auto' to try clip-level detection (default 25)")
    parser.add_argument("--val-frac", type=float, default=0.2, help="Validation fraction per-class (default 0.2)")
    parser.add_argument("--seed", type=int, default=1337, help="Random seed for splitting")
    parser.add_argument("--gen-gloss-csv", action="store_true", help="Generate gloss_map.csv at --out (uses models/gloss_to_text.json if present)")
    parser.add_argument("--dry-run", action="store_true", help="Don't actually write videos; just simulate")
    parser.add_argument("--min-frames", type=int, default=2, help="Minimum frames to produce a video (default 2)")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing mp4 outputs")
    args = parser.parse_args(argv)

    if not args.src.exists():
        print("ERROR: --src not found:", args.src)
        sys.exit(1)

    args.out.mkdir(parents=True, exist_ok=True)

    logger.info("Converting frames from %s -> %s (fps=%s, val_frac=%.2f, min_frames=%d)", args.src, args.out, args.fps, args.val_frac, args.min_frames)
    summary = build_videos(args.src, args.out, args.fps, val_frac=args.val_frac, seed=args.seed, dry_run=args.dry_run, min_frames=args.min_frames, overwrite=args.overwrite)
    logger.info("Conversion summary: classes=%d clips=%d written=%d skipped=%d",
                summary.get("classes", 0), summary.get("clips_total", 0), summary.get("written", 0), summary.get("skipped", 0))

    if args.gen_gloss_csv:
        models_json = Path(__file__).resolve().parent.parent / "models" / "gloss_to_text.json"
        csv_path = gen_gloss_csv(args.out, models_json if models_json.exists() else None)
        logger.info("Wrote gloss CSV to %s", csv_path)

    logger.info("Done.")


if __name__ == "__main__":
    main()
