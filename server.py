import asyncio
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
import uvicorn

from config import PORT, STORAGE_CACHE_DIR, MODEL_FISH_FREE, MODEL_GEMINI_TTS, MODEL_EDGE_FALLBACK, OPENROUTER_API_KEY, GEMINI_API_KEY
from providers.base import TtsTurn
from router import route_tts
from modules.cache import compute_cache_key, get_cached_audio, save_cached_audio
from modules.converter import convert_wav_to_mp3

# Windows Selector Loop Policy for clean child process handling
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app = FastAPI(
    title="Unified Audio & Speech Engine",
    version="1.0.0",
    description="Centralized speech synthesis, karaoke timestamps, and audio conversion service"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TimedWordsRequest(BaseModel):
    text: str
    voice: Optional[str] = "auto"
    model: Optional[str] = "auto"
    rate: Optional[str] = "+0%"
    instructions: Optional[str] = None

class TurnItem(BaseModel):
    text: str
    voice: Optional[str] = "Charon"
    instructions: Optional[str] = None

class SynthesizeRequest(BaseModel):
    text: Optional[str] = None
    turns: Optional[List[TurnItem]] = None
    voice: Optional[str] = "auto"
    model: Optional[str] = "auto"
    rate: Optional[str] = "+0%"
    instructions: Optional[str] = None
    format: Optional[str] = "mp3"

@app.get("/")
def root():
    return {
        "service": "Audio Engine Microservice",
        "status": "online",
        "docs": "/docs",
        "health": "/health",
        "models": "/v1/models"
    }

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "audio-service",
        "port": PORT,
        "models": [MODEL_FISH_FREE, MODEL_GEMINI_TTS, MODEL_EDGE_FALLBACK],
        "geminiConfigured": bool(OPENROUTER_API_KEY or GEMINI_API_KEY),
    }

@app.get("/v1/models")
def list_models():
    return {
        "models": [
            {
                "id": "auto",
                "name": "Auto (Intelligent Routing)",
                "desc": "Selects Fish Audio Free for single-voice, Gemini 3.8 Flash for multi-actor stories",
                "pricing": "Optimal / Free first"
            },
            {
                "id": MODEL_FISH_FREE,
                "name": "Fish Audio S3 Pro (Free)",
                "desc": "High-fidelity expressive single-speaker neural narration",
                "pricing": "₹0.00 / Free"
            },
            {
                "id": MODEL_GEMINI_TTS,
                "name": "Gemini 3.8 Flash TTS",
                "desc": "Multi-character drama and acting with emotional direction",
                "pricing": "~$0.014/min (₹1.15/min)"
            },
            {
                "id": MODEL_EDGE_FALLBACK,
                "name": "Microsoft Edge-TTS (Fallback)",
                "desc": "100% Free unlimited local neural fallback",
                "pricing": "FREE ₹0"
            }
        ]
    }

@app.post("/v1/tts/timed-words")
async def generate_timed_words(req: TimedWordsRequest):
    """
    Main endpoint for 2D Explainer, 2D Vista Story, and 3D Blender Videos.
    Returns audio URL + array of exact word timestamps (w, off, dur).
    """
    clean_text = req.text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    voice = req.voice if req.voice != "auto" else None
    model = req.model or "auto"
    rate = req.rate or "+0%"

    cache_key = compute_cache_key(model, voice or "default", rate, clean_text)
    cached = get_cached_audio(cache_key, ext="mp3")

    if cached:
        audio_bytes, duration, words = cached
        return {
            "audioUrl": f"/v1/audio/cache/{cache_key}.mp3",
            "duration": duration,
            "words": words,
            "modelUsed": f"{model} (cached)",
            "cached": True,
        }

    # Generate speech
    res = await route_tts(
        input_data=clean_text,
        voice=voice,
        model=model,
        rate=rate,
        instructions=req.instructions,
    )

    # Convert to MP3 if returned as WAV
    final_audio = res.audio_bytes
    if res.content_type == "audio/wav":
        final_audio = convert_wav_to_mp3(res.audio_bytes)

    # Never cache fallback audio under the requested model's key (it poisons
    # later "cached" responses with the wrong provider's voice).
    if not getattr(res, "fallback_reason", ""):
        save_cached_audio(cache_key, final_audio, res.duration, res.words, ext="mp3")

    return {
        "audioUrl": f"/v1/audio/cache/{cache_key}.mp3",
        "duration": res.duration,
        "words": res.words,
        "modelUsed": res.model_used,
        "fallbackReason": getattr(res, "fallback_reason", "") or "",
        "cached": False,
    }

@app.post("/v1/tts/synthesize")
async def synthesize_speech(req: SynthesizeRequest):
    """
    Endpoint for Audio Stories Studio and direct audio playback.
    Supports single text or multi-turn dialogues. Returns binary audio.
    """
    if req.turns and len(req.turns) > 0:
        input_data = [TtsTurn(text=t.text, voice=t.voice, instructions=t.instructions) for t in req.turns]
        cache_id = "|".join(f"{t.voice}:{t.text}" for t in req.turns)
    elif req.text and req.text.strip():
        input_data = req.text.strip()
        cache_id = req.text.strip()
    else:
        raise HTTPException(status_code=400, detail="Provide either 'text' or 'turns'")

    voice = req.voice if req.voice != "auto" else None
    model = req.model or "auto"
    rate = req.rate or "+0%"
    req_format = (req.format or "mp3").lower()

    cache_key = compute_cache_key(model, voice or "default", rate, f"{cache_id}:{req_format}")
    cached = get_cached_audio(cache_key, ext=req_format)

    if cached:
        audio_bytes, duration, _ = cached
        content_type = "audio/mpeg" if req_format == "mp3" else "audio/wav"
        return Response(
            content=audio_bytes,
            media_type=content_type,
            headers={
                "X-Audio-Duration": str(duration),
                "X-Model-Used": f"{model} (cached)",
                "Cache-Control": "public, max-age=86400",
            }
        )

    res = await route_tts(
        input_data=input_data,
        voice=voice,
        model=model,
        rate=rate,
        instructions=req.instructions,
    )

    final_audio = res.audio_bytes
    final_content_type = res.content_type

    if req_format == "mp3" and res.content_type == "audio/wav":
        final_audio = convert_wav_to_mp3(res.audio_bytes)
        final_content_type = "audio/mpeg"

    if not getattr(res, "fallback_reason", ""):
        save_cached_audio(cache_key, final_audio, res.duration, res.words, ext=req_format)

    return Response(
        content=final_audio,
        media_type=final_content_type,
        headers={
            "X-Audio-Duration": str(res.duration),
            "X-Model-Used": res.model_used,
            "Cache-Control": "public, max-age=86400",
        }
    )

@app.post("/v1/audio/convert")
async def convert_audio_endpoint(request: Request):
    """Converts uploaded raw WAV body to 320kbps MP3."""
    wav_bytes = await request.body()
    if not wav_bytes:
        raise HTTPException(status_code=400, detail="Empty audio body")
    mp3_bytes = convert_wav_to_mp3(wav_bytes)
    return Response(content=mp3_bytes, media_type="audio/mpeg")

@app.get("/v1/audio/cache/{filename}")
def serve_cached_audio(filename: str):
    file_path = STORAGE_CACHE_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    media_type = "audio/mpeg" if filename.endswith(".mp3") else "audio/wav"
    return FileResponse(file_path, media_type=media_type)

if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=PORT, loop="none")
