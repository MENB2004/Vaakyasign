# backend/app/api/downloads.py
import logging
import mimetypes
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse, FileResponse
import aiofiles

logger = logging.getLogger(__name__)
router = APIRouter()

# Search locations (in order) for animation files
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/app -> backend
SEARCH_PATHS = [
    BASE_DIR.parent / "msl-app" / "public" / "assets", # development path
    BASE_DIR / "static" / "assets",  # when frontend build copied to backend/static
    BASE_DIR / "assets",             # alternative: backend/assets
]

def find_file_recursive(directory: Path, filename: str) -> Optional[Path]:
    """
    Look for filename recursively under a directory.
    """
    for candidate in directory.rglob(filename):
        if candidate.is_file():
            return candidate
    return None

def find_file_exact(filename: str) -> Optional[Path]:
    """
    Look for exact filename under SEARCH_PATHS.
    """
    # Sanitize: if filename starts with assets/ or /assets/, strip it
    clean_name = filename.lstrip("/").replace("assets/", "", 1).lstrip("/")
    
    for p in SEARCH_PATHS:
        if not p.exists(): continue
        # Try direct match with absolute/relative filename
        candidate = p / clean_name
        if candidate.exists() and candidate.is_file():
            return candidate
        # Try recursive match (for subfolders like 'clips/')
        found = find_file_recursive(p, clean_name)
        if found:
            return found
    return None

def find_file_try_exts(stem: str) -> Optional[Path]:
    """
    Try to resolve a filename without extension by testing the TRY_EXTS list.
    Returns first match.
    """
    for ext in TRY_EXTS:
        cand_name = stem + ext
        found = find_file_exact(cand_name)
        if found:
            return found
    return None

def find_file(filename: str) -> Optional[Path]:
    """
    Resolve filename: if filename has an extension, try exact; otherwise try common extensions.
    """
    # exact first
    exact = find_file_exact(filename)
    if exact:
        return exact

    # if no extension provided, try candidate extensions
    stem = Path(filename).stem
    # If user passed "name.mp4" but it wasn't found, also try without ext variants (unlikely)
    if "." not in filename:
        found = find_file_try_exts(stem)
        if found:
            return found
    else:
        # user passed ext but file not found; try alternative exts with same stem
        found = find_file_try_exts(stem)
        if found:
            return found

    return None

def _parse_range_header(range_header: str, file_size: int) -> Optional[Tuple[int, int]]:
    if not range_header:
        return None
    if not range_header.startswith("bytes="):
        return None
    range_spec = range_header.split("=", 1)[1].strip()
    if "-" not in range_spec:
        return None
    start_str, end_str = range_spec.split("-", 1)
    try:
        if start_str == "":
            suffix_length = int(end_str)
            if suffix_length <= 0:
                return None
            start = max(0, file_size - suffix_length)
            end = file_size - 1
        elif end_str == "":
            start = int(start_str)
            end = file_size - 1
        else:
            start = int(start_str)
            end = int(end_str)
        if start < 0 or end < 0 or start > end or start >= file_size:
            return None
        end = min(end, file_size - 1)
        return start, end
    except ValueError:
        return None

async def _stream_file_range(path: Path, start: int, end: int):
    async with aiofiles.open(path, "rb") as f:
        await f.seek(start)
        remaining = end - start + 1
        while remaining > 0:
            chunk_size = min(CHUNK_SIZE, remaining)
            data = await f.read(chunk_size)
            if not data:
                break
            remaining -= len(data)
            yield data

@router.get("/animation/{raw_filename}", summary="Download animation file (supports Range and auto-ext resolution)")
async def download_animation_file(request: Request, raw_filename: str):
    """
    GET /api/downloads/animation/<filename>
    - If <filename> has no extension, server tries common extensions (.mp4, .webm, .glb, ...)
    - Supports Range header for streaming/seek (returns 206 Partial Content)
    """
    filename = _sanitize_filename(raw_filename)
    found = find_file(filename)
    if not found:
        logger.debug("Requested file not found (after try-exts): %s", filename)
        raise HTTPException(status_code=404, detail="file not found")

    # Ensure we use the real filename (with extension)
    real_name = found.name
    file_size = found.stat().st_size
    mime_type, _ = mimetypes.guess_type(str(found))
    if not mime_type:
        mime_type = "application/octet-stream"

    range_header = request.headers.get("range")
    if range_header:
        parsed = _parse_range_header(range_header, file_size)
        if not parsed:
            content_range = f"bytes */{file_size}"
            return Response(status_code=416, content="Requested Range Not Satisfiable", headers={"Content-Range": content_range})
        start, end = parsed
        content_length = end - start + 1
        headers = {
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(content_length),
            "Cache-Control": "public, max-age=31536000",
            # Use inline for video streaming so browser can play in-page.
            "Content-Disposition": f'inline; filename="{real_name}"',
            "Content-Type": mime_type,
        }
        return StreamingResponse(_stream_file_range(found, start, end), status_code=206, headers=headers, media_type=mime_type)

    # No range header -> full file
    headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "public, max-age=31536000",
        # Use attachment for direct download to encourage correct save name; for preview, browsers still play inline.
        "Content-Disposition": f'attachment; filename="{real_name}"',
    }
    return FileResponse(found, headers=headers, media_type=mime_type)
