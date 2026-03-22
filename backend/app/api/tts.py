import ssl
import json
import logging
from urllib.request import Request, urlopen
from urllib.parse import quote
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("")
@router.get("/")
async def text_to_speech(text: str, lang: str = "ml"):
    if not text:
        raise HTTPException(status_code=400, detail="text query parameter is required")
        
    try:
        # Proxy to Google Translate TTS to bypass frontend CORS blocks
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&q={quote(text)}&tl={lang}&client=tw-ob"
        
        req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        # Disable strict SSL context to avoid certificate errors on some local setups
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        
        with urlopen(req, context=ctx) as response:
            audio_data = response.read()
            
        return Response(content=audio_data, media_type="audio/mpeg")
    except Exception as e:
        logger.exception("TTS proxy failed")
        raise HTTPException(status_code=500, detail=str(e))
