# backend/app/api/dataset.py
import logging
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Directory where synthetic clips will be stored
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data" / "ISL_SUBSET_SYNTHETIC"

@router.post("/upload-synthetic")
async def upload_synthetic_clip(
    file: UploadFile = File(...),
    gloss: str = Form(...),
):
    """
    Receive a synthetic clip for a specific gloss and save it.
    """
    clean_gloss = gloss.strip().upper().replace(" ", "_")
    if not clean_gloss:
        raise HTTPException(status_code=400, detail="Invalid gloss")

    # Create directory for the gloss if it doesn't exist
    gloss_dir = DATA_DIR / clean_gloss
    gloss_dir.mkdir(parents=True, exist_ok=True)

    # Generate a unique filename (e.g., using timestamp or counting existing)
    # For simplicity, we'll just count existing files
    existing_clips = list(gloss_dir.glob("*.webm")) + list(gloss_dir.glob("*.mp4"))
    clip_id = len(existing_clips) + 1
    
    # Use extension from original filename if possible, otherwise .webm
    ext = Path(file.filename).suffix if file.filename else ".webm"
    if not ext:
        ext = ".webm"
        
    save_path = gloss_dir / f"{clean_gloss.lower()}_{clip_id:04d}{ext}"

    logger.info("Saving synthetic clip for %s to %s", clean_gloss, save_path)

    try:
        with open(save_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        return {
            "status": "success",
            "gloss": clean_gloss,
            "path": str(save_path.relative_to(BASE_DIR)),
            "filename": save_path.name
        }
    except Exception as e:
        logger.error("Failed to save synthetic clip: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to save clip: {str(e)}")
