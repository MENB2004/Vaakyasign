#!/usr/bin/env python3
import os
import json
import shutil
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "ISL_SUBSET"
GENERATED_DIR = BASE_DIR / "data" / "ISL_SUBSET_SYNTHETIC"
FRONTEND_PUBLIC_DIR = BASE_DIR.parent / "msl-app" / "public"
ASSETS_CLIPS_DIR = FRONTEND_PUBLIC_DIR / "assets" / "clips"
ANIMATIONS_JSON_PATH = FRONTEND_PUBLIC_DIR / "animations.json"

def register_clips():
    ASSETS_CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Load existing animations map
    animations_map = {}
    if ANIMATIONS_JSON_PATH.exists():
        with open(ANIMATIONS_JSON_PATH, "r", encoding="utf-8") as f:
            animations_map = json.load(f)
    
    # 1. Scan original ISL_SUBSET
    print(f"Scanning {DATA_DIR}...")
    for gloss_dir in DATA_DIR.iterdir():
        if not gloss_dir.is_dir() or gloss_dir.name in ["train", "val", "sentences"]:
            continue
        
        gloss = gloss_dir.name.upper()
        clips = list(gloss_dir.glob("*.mp4")) + list(gloss_dir.glob("*.webm"))
        
        if clips:
            # Use the first clip as the representative one
            src_clip = clips[0]
            dst_name = f"{gloss.lower()}_dataset{src_clip.suffix}"
            dst_path = ASSETS_CLIPS_DIR / dst_name
            
            print(f"  Registering dataset clip for {gloss}: {dst_name}")
            shutil.copy2(src_clip, dst_path)
            
            # Update map: favor real clips over metarigAction if they exist
            animations_map[gloss] = {
                "file": f"assets/clips/{dst_name}",
                "label": "ISL Dataset Clip",
                "type": "video"
            }

    # 2. Scan SYNTHETIC clips if any
    if GENERATED_DIR.exists():
        print(f"Scanning {GENERATED_DIR}...")
        for gloss_dir in GENERATED_DIR.iterdir():
            if not gloss_dir.is_dir():
                continue
            
            gloss = gloss_dir.name.upper()
            clips = list(gloss_dir.glob("*.webm")) + list(gloss_dir.glob("*.mp4"))
            
            if clips:
                src_clip = clips[0]
                dst_name = f"{gloss.lower()}_synthetic{src_clip.suffix}"
                dst_path = ASSETS_CLIPS_DIR / dst_name
                
                print(f"  Registering synthetic clip for {gloss}: {dst_name}")
                shutil.copy2(src_clip, dst_path)
                
                # If no dataset clip, use synthetic
                if gloss not in animations_map or animations_map[gloss].get("label") != "ISL Dataset Clip":
                    animations_map[gloss] = {
                        "file": f"assets/clips/{dst_name}",
                        "label": "Synthetic Avatar Clip",
                        "type": "video"
                    }

    # Save updated map
    with open(ANIMATIONS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(animations_map, f, indent=2)
    
    print(f"\nSuccessfully updated {ANIMATIONS_JSON_PATH} with {len(animations_map)} entries.")

if __name__ == "__main__":
    register_clips()
