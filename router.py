import logging
from typing import List, Optional, Union, Dict, Any
from config import MODEL_FISH_FREE, MODEL_GEMINI_TTS, MODEL_EDGE_FALLBACK, GEMINI_API_KEY
from providers.base import TtsTurn, TtsResponse
from providers.fish_provider import generate_fish_speech
from providers.gemini_provider import generate_gemini_speech
from providers.gemini_direct_provider import generate_gemini_direct_speech
from providers.edge_provider import generate_edge_speech

logger = logging.getLogger("audio_router")
logging.basicConfig(level=logging.INFO)

async def route_tts(
    input_data: Union[str, List[TtsTurn]],
    voice: Optional[str] = None,
    model: str = "auto",
    rate: str = "+0%",
    instructions: Optional[str] = None,
) -> TtsResponse:
    """
    Intelligently routes audio requests according to platform policy:
    1. Multi-character / Multi-turn dialogues -> Gemini 3.8 Flash TTS
    2. Single-narrator / Video voiceovers -> Fish Audio S3 Pro Free
    3. Edge-TTS -> Strictly used as fail-safe fallback when cloud models error.
    """
    is_multi_turn = isinstance(input_data, list) and len(input_data) > 1
    clean_text = " ".join(t.text for t in input_data) if isinstance(input_data, list) else str(input_data).strip()

    target_model = model.lower().strip() if model else "auto"

    # Step 1: Decision on primary model
    if target_model == "auto":
        if is_multi_turn:
            target_model = MODEL_GEMINI_TTS
        else:
            target_model = MODEL_FISH_FREE

    logger.info(f"Routing audio request. Target: {target_model}, Multi-turn: {is_multi_turn}, Text length: {len(clean_text)}")

    # Step 2: Try Primary Model
    primary_exc = ""
    try:
        if target_model == MODEL_FISH_FREE:
            # Fish Audio S3 Pro Free
            return await generate_fish_speech(text=clean_text, voice=voice)

        elif target_model == MODEL_GEMINI_TTS:
            # Gemini 3.8 Flash TTS: prefer Google-direct when a key is configured
            # (OpenRouter audio route currently 402s on credits reservation).
            if GEMINI_API_KEY:
                return await generate_gemini_direct_speech(input_data=input_data, voice=voice or "Charon", instructions=instructions)
            return await generate_gemini_speech(input_data=input_data, voice=voice or "Charon", instructions=instructions)

        elif target_model == MODEL_EDGE_FALLBACK:
            # Explicit Edge-TTS
            return await generate_edge_speech(text=clean_text, voice=voice, rate=rate)

        else:
            # Default to Fish Audio if unspecified model
            return await generate_fish_speech(text=clean_text, voice=voice)

    except Exception as exc:
        primary_exc = str(exc)[:300]
        logger.warning(f"Primary model {target_model} failed ({exc}). Trying Fish Audio fallback next, then Edge-TTS last.")

    # Step 3: Fish Audio fallback (requested model failed -> Fish before Edge).
    # model_used stays the honest Fish model id; fallback_reason records why.
    if target_model != MODEL_FISH_FREE:
        try:
            # Fish fallback uses Fish's own default voice (requested voice may
            # be a Gemini voice name like "Charon", which Fish rejects).
            fish_res = await generate_fish_speech(text=clean_text, voice=None)
            fish_res.fallback_reason = primary_exc
            return fish_res
        except Exception as fish_exc:
            logger.warning(f"Fish fallback failed ({fish_exc}). Trying Edge-TTS last.")
            primary_exc = f"{primary_exc} | fish: {str(fish_exc)[:160]}"

    # Step 4: Zero-Cost Fail-safe Fallback to Local Edge-TTS (last resort)
    try:
        fallback_res = await generate_edge_speech(text=clean_text, voice="hi-IN-MadhurNeural", rate=rate)
        # Note in model_used that fallback was triggered
        fallback_res.model_used = f"{MODEL_EDGE_FALLBACK} (fallback from {target_model})"
        fallback_res.fallback_reason = primary_exc
        return fallback_res
    except Exception as fallback_exc:
        logger.error(f"Critical: Edge-TTS fallback also failed ({fallback_exc})")
        raise RuntimeError(f"All TTS providers failed: {fallback_exc}")
