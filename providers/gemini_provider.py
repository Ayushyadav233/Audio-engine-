import httpx
from typing import List, Optional, Union
from config import OPENROUTER_API_KEY, OPENROUTER_URL, MODEL_GEMINI_TTS
from providers.base import TtsTurn, TtsResponse
from modules.converter import get_audio_duration
from aligner import align_words_to_duration

async def generate_gemini_speech(
    input_data: Union[str, List[TtsTurn]],
    voice: str = "Charon",
    instructions: Optional[str] = None
) -> TtsResponse:
    """
    Generates single-speaker or multi-actor drama speech using Google Gemini 3.8 Flash TTS via OpenRouter.
    Supports emotional delivery cues and seamless multi-speaker dialogues in one master take.
    """
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY is not configured")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    if isinstance(input_data, list):
        # Multi-actor turns
        full_text = " ".join(t.text for t in input_data)
        turns_payload = []
        for t in input_data:
            turn_obj = {"text": t.text, "voice": t.voice or "Charon"}
            if t.instructions:
                turn_obj["instructions"] = t.instructions
            turns_payload.append(turn_obj)

        payload = {
            "model": MODEL_GEMINI_TTS,
            "input": turns_payload,
            "response_format": "wav",
        }
    else:
        full_text = input_data.strip()
        payload = {
            "model": MODEL_GEMINI_TTS,
            "input": full_text,
            "voice": voice or "Charon",
            "response_format": "wav",
        }
        if instructions:
            payload["instructions"] = instructions

    async with httpx.AsyncClient(timeout=180.0) as client:
        res = await client.post(OPENROUTER_URL, headers=headers, json=payload)
        if res.status_code != 200:
            raise RuntimeError(f"Gemini 3.8 Flash TTS failed with status {res.status_code}: {res.text[:200]}")
        audio_bytes = res.content

    duration = get_audio_duration(audio_bytes, ext="wav")
    words = align_words_to_duration(full_text, duration)

    return TtsResponse(
        audio_bytes=audio_bytes,
        content_type="audio/wav",
        duration=duration,
        model_used=MODEL_GEMINI_TTS,
        words=words,
    )
