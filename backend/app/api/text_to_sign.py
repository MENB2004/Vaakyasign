# backend/app/api/text_to_sign.py
import json
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.stub_models import text_to_gloss_and_animation
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Response model: kept backward-compatible (gloss, animation).
# Added animation_file as optional additional metadata (clients may ignore it).
class TextIn(BaseModel):
    text: str

class TextOut(BaseModel):
    gloss: str
    animation: str
    animation_file: Optional[str] = None
    translated_text: Optional[str] = None

# Helper: attempt to load animations.json from backend/static/assets/
def _load_animations_map() -> dict:
    """
    Look for backend/static/assets/animations.json and return parsed object if present.
    If not found or invalid, returns an empty dict.
    """
    base_dir = Path(__file__).resolve().parent.parent.parent  # backend/app -> backend
    anim_json_paths = [
        base_dir / "static" / "assets" / "animations.json",  # when front build copied into backend/static
        base_dir / "assets" / "animations.json",             # alternative if assets stored under backend/assets
        base_dir.parent / "msl-app" / "public" / "animations.json", # dev fallback
    ]
    for p in anim_json_paths:
        if p.exists():
            try:
                with p.open("r", encoding="utf-8") as fh:
                    return json.load(fh)
            except Exception as e:
                logger.warning("Failed to parse animations.json at %s: %s", str(p), e)
                return {}
    return {}

@router.post("/", response_model=TextOut)
async def text_to_sign(payload: TextIn):
    text = (payload.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text is required")

    logger.info("text_to_sign request received; text length=%d", len(text))

    try:
        # Model / pipeline call (replace stub with real inference)
        result = text_to_gloss_and_animation(text)
        gloss = result.get("gloss", "")
        animation_key = result.get("animation", "")

        # Try to resolve a filename for the animation if animations.json exists
        animation_file = None
        try:
            anim_map = _load_animations_map()
            if anim_map and animation_key:
                entry = anim_map.get(animation_key) or anim_map.get(gloss)
                # entry could be string filename or an object { clip: "...", file: "...", label: "..." }
                if isinstance(entry, str):
                    animation_file = entry
                elif isinstance(entry, dict):
                    animation_file = entry.get("file") or entry.get("clip")
        except Exception:
            # Non-fatal — just log
            logger.exception("Error resolving animation file for key=%s", animation_key)

        response = {
            "gloss": gloss, 
            "animation": animation_key,
            "translated_text": result.get("translated_text")
        }
        if animation_file:
            response["animation_file"] = animation_file

        return response

    except Exception as e:
        # Log full exception for debugging, but return generic message to client
        logger.exception("Error during text->sign processing")
        raise HTTPException(status_code=500, detail=f"internal server error: {str(e)}")
