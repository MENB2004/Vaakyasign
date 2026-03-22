# backend/app/api/admin_gloss.py
import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import APIRouter, Header, HTTPException, Body, Query
from fastapi.responses import JSONResponse
from datetime import datetime
import shutil

from app.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

GLOSS_FILE = Path(__file__).resolve().parent.parent.parent / "models" / "gloss_to_text.json"
BACKUP_DIR = GLOSS_FILE.parent / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

def _require_admin_key(x_admin_key: Optional[str]):
    """
    If settings.ADMIN_API_KEY is set (non-empty), require the header X-Admin-Key to match.
    """
    admin_key = getattr(settings, "ADMIN_API_KEY", None)
    if admin_key:
        if not x_admin_key:
            raise HTTPException(status_code=401, detail="Missing admin key")
        if x_admin_key != admin_key:
            raise HTTPException(status_code=403, detail="Invalid admin key")


def _backup_existing():
    if GLOSS_FILE.exists():
        ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        dst = BACKUP_DIR / f"{GLOSS_FILE.name}.{ts}.bak"
        shutil.copy2(GLOSS_FILE, dst)
        logger.info("Backed up existing gloss map to %s", dst)
        return dst
    return None


@router.post("/gloss", tags=["admin"])
async def update_gloss_map(
    payload: Dict[str, Any] = Body(...),
    replace: bool = Query(True, description="If true, replace the mapping. If false, merge payload into existing mapping."),
    x_admin_key: Optional[str] = Header(None, alias="X-Admin-Key"),
):
    """
    Replace or update the gloss_to_text.json mapping.
    - Payload should be a dict { "GLOSS": "text", ... }.
    - Query param `replace` (default true): if false, the payload will be merged into existing mapping (payload keys overwrite existing keys).
    If `settings.ADMIN_API_KEY` is set, the X-Admin-Key header is required and must match.
    """
    # Optional admin key enforcement
    _require_admin_key(x_admin_key)

    # Validate payload type
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Expecting JSON object mapping gloss->text")

    # Basic validation for keys/values
    for k, v in payload.items():
        if not isinstance(k, str) or not isinstance(v, str):
            raise HTTPException(status_code=400, detail="All keys and values must be strings")

    # Load current mapping (if merging)
    current = {}
    try:
        if GLOSS_FILE.exists():
            with GLOSS_FILE.open("r", encoding="utf-8") as fh:
                current = json.load(fh)
                if not isinstance(current, dict):
                    logger.warning("Existing gloss file did not contain a dict; starting from empty mapping.")
                    current = {}
    except Exception:
        logger.exception("Failed to read existing gloss mapping; proceeding with empty mapping.")
        current = {}

    # Determine new mapping
    if replace:
        new_map = dict(payload)
        action = "replaced"
    else:
        new_map = dict(current)
        new_map.update(payload)  # payload overwrites existing keys
        action = "merged"

    # Backup existing file
    try:
        _backup_existing()
    except Exception:
        logger.exception("Failed to backup existing gloss_to_text.json; aborting")
        raise HTTPException(status_code=500, detail="Failed to backup existing mapping")

    # Write atomically
    try:
        tmp = GLOSS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(new_map, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(GLOSS_FILE)
        logger.info("Wrote new gloss mapping (%s) with %d entries", action, len(new_map))
    except Exception as e:
        logger.exception("Failed to write new gloss mapping: %s", e)
        raise HTTPException(status_code=500, detail="Failed to write mapping")

    # Try reloading in running model modules (best-effort)
    reload_msgs = []
    try:
        from importlib import import_module
        rm = import_module("app.models.real_model")
        sm = import_module("app.models.stub_models")

        # prefer calling reload_gloss_map if available
        if hasattr(rm, "reload_gloss_map"):
            try:
                rm.reload_gloss_map()
                reload_msgs.append("real_model.reload_gloss_map()")
            except Exception:
                logger.exception("real_model.reload_gloss_map() failed")
        else:
            # fallback: set internal var if present
            if hasattr(rm, "_gloss_to_text"):
                rm._gloss_to_text = new_map
                reload_msgs.append("real_model._gloss_to_text updated")

        if hasattr(sm, "reload_gloss_map"):
            try:
                sm.reload_gloss_map()
                reload_msgs.append("stub_models.reload_gloss_map()")
            except Exception:
                logger.exception("stub_models.reload_gloss_map() failed")
        else:
            if hasattr(sm, "_GLOSS_MAP"):
                sm._GLOSS_MAP = new_map
                reload_msgs.append("stub_models._GLOSS_MAP updated")
    except Exception:
        logger.exception("Failed to reload mapping into model modules")

    return JSONResponse({"status": "ok", "action": action, "entries": len(new_map), "reload": reload_msgs})
