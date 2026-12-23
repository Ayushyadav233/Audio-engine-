import edge_tts
from typing import Optional
from config import MODEL_EDGE_FALLBACK, DEFAULT_EDGE_VOICE
from providers.base import TtsResponse

async def generate_edge_speech(
    text: str,
    voice: Optional[str] = None,
    rate: str = "+0%"
) -> TtsResponse:
    """
    Generates 100% free, unlimited speech using local Microsoft Edge-TTS.
    Collects native millisecond-level WordBoundary timestamps directly from the stream.
    Used as the ultimate zero-cost fallback when cloud APIs are unavailable.
    """
    selected_voice = voice or DEFAULT_EDGE_VOICE
    communicate = edge_tts.Communicate(text.strip(), selected_voice, rate=rate, boundary="WordBoundary")

    audio_chunks = []
    words = []

    async for chunk in communicate.stream():
        c_type = chunk.get("type")
        if c_type == "audio":
            audio_chunks.append(chunk["data"])
        elif c_type == "WordBoundary":
            raw_w = (chunk.get("text") or "").strip()
            if raw_w:
                words.append({
                    "w": raw_w,
                    "off": round(chunk["offset"] / 10_000_000, 3),
                    "dur": round(chunk["duration"] / 10_000_000, 3),
                })

    audio_bytes = b"".join(audio_chunks)
    if not audio_bytes:
        raise RuntimeError("Edge-TTS produced 0 bytes of audio")

    # Determine duration from the last word boundary offset + duration, or default
    duration = 0.0
    if words:
        duration = round(words[-1]["off"] + words[-1]["dur"] + 0.1, 3)
    else:
        duration = round(len(audio_bytes) / 16000.0, 3)

    return TtsResponse(
        audio_bytes=audio_bytes,
        content_type="audio/mpeg",
        duration=duration,
        model_used=MODEL_EDGE_FALLBACK,
        words=words,
    )
