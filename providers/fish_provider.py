import httpx
from typing import Optional
from config import OPENROUTER_API_KEY, OPENROUTER_URL, MODEL_FISH_FREE, VOICE_FISH_DEFAULT
from providers.base import TtsResponse
from modules.converter import get_audio_duration
from aligner import align_words_to_duration

async def generate_fish_speech(text: str, voice: Optional[str] = None) -> TtsResponse:
    """
    Generates single-speaker speech using Fish Audio S3 Pro Free via OpenRouter.
    Produces high-fidelity, expressive, natural audio.
    """
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY is not configured")

    selected_voice = voice or VOICE_FISH_DEFAULT

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL_FISH_FREE,
        "input": text.strip(),
        "voice": selected_voice,
        "response_format": "mp3",
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        res = await client.post(OPENROUTER_URL, headers=headers, json=payload)
        if res.status_code != 200:
            raise RuntimeError(f"Fish Audio S3 Pro failed with status {res.status_code}: {res.text[:200]}")
        audio_bytes = res.content

    duration = get_audio_duration(audio_bytes, ext="mp3")
    words = align_words_to_duration(text, duration)

    return TtsResponse(
        audio_bytes=audio_bytes,
        content_type="audio/mpeg",
        duration=duration,
        model_used=MODEL_FISH_FREE,
        words=words,
    )
