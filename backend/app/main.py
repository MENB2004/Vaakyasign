# backend/app/main.py
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse

from app.config import settings
from app.api import text_to_sign, video_to_gloss, downloads, admin_gloss, tts, dataset

# ------------------------------------------------------------
# Basic app and logging setup
# ------------------------------------------------------------
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="VaakyaSign Backend - FastAPI")

# ------------------------------------------------------------
# Global settings and prefix
# ------------------------------------------------------------
api_prefix = settings.API_PREFIX.rstrip("/")

# ------------------------------------------------------------
# CORS configuration
# ------------------------------------------------------------
allowed_origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:5175",
    "http://localhost:5176",
    "http://localhost:5177",
    "http://localhost:5178",
    "http://localhost:5179",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175",
    "http://127.0.0.1:5176",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request, call_next):
    origin = request.headers.get("origin")
    method = request.method
    url = request.url
    logger.info(">>> REQUEST: %s %s | Origin: %s", method, url, origin)
    
    try:
        response = await call_next(request)
        logger.info("<<< RESPONSE: %d for %s %s", response.status_code, method, url)
        return response
    except Exception as e:
        logger.error("!!! ERROR processing %s %s: %s", method, url, e)
        raise

logger.info("CORS configured for origins: %s", allowed_origins)

# ------------------------------------------------------------
# Health check
# ------------------------------------------------------------
@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok", "api_prefix": api_prefix}

# ------------------------------------------------------------
# API Routers
# ------------------------------------------------------------
app.include_router(text_to_sign.router, prefix=f"{api_prefix}/text-to-sign", tags=["text-to-sign"])
app.include_router(video_to_gloss.router, prefix=f"{api_prefix}/video2gloss", tags=["video2gloss"])
app.include_router(downloads.router, prefix=f"{api_prefix}/downloads", tags=["downloads"])
app.include_router(admin_gloss.router, prefix=f"{api_prefix}/admin", tags=["admin"])
app.include_router(tts.router, prefix=f"{api_prefix}/tts", tags=["tts"])
app.include_router(dataset.router, prefix=f"{api_prefix}/dataset", tags=["dataset"])

# ------------------------------------------------------------
# Static Frontend (React build)
# ------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
FRONTEND_DIR = BASE_DIR / "static"
ASSETS_DIR = FRONTEND_DIR / "assets"

if ASSETS_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(ASSETS_DIR)), name="static-assets")
    logger.info("Mounted static assets at /static -> %s", ASSETS_DIR)
else:
    logger.warning("Static assets folder not found at %s", ASSETS_DIR)

INDEX_HTML = FRONTEND_DIR / "index.html"
if INDEX_HTML.exists():
    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str):
        if full_path.startswith(api_prefix.lstrip("/")):
            raise HTTPException(status_code=404)
        return FileResponse(INDEX_HTML)
else:
    @app.get("/", include_in_schema=False)
    async def index_missing():
        return JSONResponse({
            "status": "ok",
            "message": "Frontend build not found. Put React build in backend/static/"
        })

# ------------------------------------------------------------
# Startup: Initialize REAL model (IMPORTANT FIX HERE)
# ------------------------------------------------------------
@app.on_event("startup")
async def startup_event():
    """
    Load the REAL R3D-18 model once at startup.
    """
    logger.info("Starting Vakyasign Backend...")
    try:
        from app.models import real_model

        # 🔴 IMPORTANT: pass the MODEL FILE, not a directory
        model_path = Path(__file__).resolve().parent.parent / "models" / "vakyasign_subset_v1.pth"

        logger.info("Loading real model from: %s", model_path)

        if not model_path.exists():
            logger.error("❌ Model file not found: %s", model_path)
            return

        real_model.initialize_models(model_path)
        
        # 🔴 IMPORTANT: Initialize stub models to load the gloss map for reverse lookup
        from app.models import stub_models
        stub_models.initialize_models()

        logger.info("✅ Real and Stub models initialized successfully.")

    except Exception as e:
        logger.exception("❌ Real model initialization failed — using stub only.")
