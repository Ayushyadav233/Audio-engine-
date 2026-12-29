"""Google-direct Gemini TTS provider.

Serves google/gemini-3.8-flash-tts via the Generative Language API
(generativelanguage.googleapis.com) using GEMINI_API_KEY. Preferred over the
OpenRouter /audio/speech route when a direct key is configured: OpenRouter
currently returns 402 weight_exceeds_budget for this model even on tiny
requests (verified 2026-12-29), which silently degraded every Gemini request
to Edge-TTS. This provider returns the real model id in model_used.
"""
import base64
import io
import wave
from typing import List, Optional, Union

import httpx

from config import GEMINI_API_KEY, GOOGLE_TTS_URL, MODEL_GEMINI_TTS
from providers.base import TtsTurn, TtsResponse
from modules.converter import get_audio_duration
from aligner import align_words_to_duration

_VOICES = {v.lower(): v for v in (
    "Charon", "Kore", "Puck", "Fenrir", "Leda", "Orus", "Zephyr", "Aoede",
    "Callirrhoe", "Autonoe", "Despina", "Erinome", "Gacrux", "Laomedeia",
    "Merope", "Sadachbia", "Sadaltager", "Sulafat", "Vindemiatrix",
)}


def _canonical_voice(voice: Optional[str]) -> str:
    if voice:
        hit = _VOICES.get(str(voice).strip().lower())
        if hit:
            return hit
    return "Charon"


def _wrap_pcm(pcm: bytes) -> bytes:
    if pcm[:4] == b"RIFF":
        return pcm
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(pcm)
    return buf.getvalue()


async def generate_gemini_direct_speech(
    input_data: Union[str, List[TtsTurn]],
    voice: str = "Charon",
    instructions: Optional[str] = None,
) -> TtsResponse:
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured")

    if isinstance(input_data, list):
        # Direct API speaks one voice per request; multi-turn text is joined
        # (per-turn voices remain an OpenRouter-route feature).
        spoken = " ".join(t.text for t in input_data).strip()
    else:
        spoken = str(input_data).strip()
    prompt_text = f"{instructions}\n{spoken}" if instructions else spoken

    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": _canonical_voice(voice)}}
            },
        },
    }
    headers = {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"}
    # Direct API expects "models/gemini-3.8-flash-tts" (no "google/" publisher prefix).
    direct_id = MODEL_GEMINI_TTS.split("/")[-1]
    url = f"{GOOGLE_TTS_URL}/models/{direct_id}:generateContent"
    async with httpx.AsyncClient(timeout=180.0) as client:
        res = await client.post(url, headers=headers, json=payload)
        if res.status_code != 200:
            raise RuntimeError(
                f"Gemini direct TTS failed with status {res.status_code}: {res.text[:200]}")
        data = res.json()

    parts = (data.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    audio_bytes = b""
    for part in parts:
        inline = part.get("inlineData") or {}
        if inline.get("data"):
            audio_bytes = base64.b64decode(inline["data"])
            break
    if not audio_bytes:
        raise RuntimeError("Gemini direct TTS returned no audio data")
    audio_bytes = _wrap_pcm(audio_bytes)

    duration = get_audio_duration(audio_bytes, ext="wav")
    words = align_words_to_duration(spoken, duration)
    return TtsResponse(
        audio_bytes=audio_bytes,
        content_type="audio/wav",
        duration=duration,
        model_used=MODEL_GEMINI_TTS,
        words=words,
    )
