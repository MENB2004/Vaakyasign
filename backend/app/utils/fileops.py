# backend/app/utils/fileops.py
import os
from pathlib import Path
import uuid
import logging
from typing import Union

from fastapi import HTTPException
from app.config import settings

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 64  # 64KB


def ensure_upload_dir():
    """Ensure the upload directory exists."""
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)


def save_upload_file(upload_file) -> str:
    """
    Save a Starlette UploadFile to disk and return the absolute path as string.
    - Streams in chunks (low memory)
    - Enforces MAX_UPLOAD_SIZE_MB from settings (if > 0)
    - Raises HTTPException(413) if file exceeds max size
    """
    ensure_upload_dir()

    filename = getattr(upload_file, "filename", "") or ""
    ext = Path(filename).suffix if filename else ""
    out_name = f"{uuid.uuid4().hex}{ext}"
    out_path = Path(settings.UPLOAD_DIR) / out_name

    max_bytes = int(getattr(settings, "MAX_UPLOAD_SIZE_MB", 0) or 0) * 1024 * 1024
    total_written = 0

    try:
        with out_path.open("wb") as f_out:
            while True:
                chunk = upload_file.file.read(CHUNK_SIZE)
                if not chunk:
                    break
                f_out.write(chunk)
                total_written += len(chunk)

                # Enforce upload size limit
                if max_bytes and total_written > max_bytes:
                    f_out.close()
                    try:
                        out_path.unlink(missing_ok=True)
                    except Exception:
                        logger.exception("Failed to remove oversized partial upload: %s", out_path)
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Max allowed size is {settings.MAX_UPLOAD_SIZE_MB} MB."
                    )

    except HTTPException:
        # propagate known error
        raise
    except Exception as e:
        logger.exception("Error saving uploaded file: %s", e)
        raise HTTPException(status_code=500, detail="Internal error while saving upload.")
    finally:
        try:
            upload_file.file.close()
        except Exception:
            pass

    abs_path = str(out_path.resolve())
    logger.info("Saved uploaded file: %s (%.2f KB)", abs_path, total_written / 1024)
    return abs_path


def remove_file(path: Union[str, Path]):
    """
    Safely remove a file (no error if not found).
    """
    try:
        if not path:
            return
        p = Path(path)
        if p.exists():
            p.unlink()
            logger.debug("Removed temporary file: %s", p)
    except FileNotFoundError:
        pass
    except Exception:
        logger.exception("Failed to remove file: %s", path)
