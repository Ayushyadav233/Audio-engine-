import hashlib
import json
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
from config import STORAGE_CACHE_DIR

def compute_cache_key(model: str, voice: str, rate: str, payload_str: str) -> str:
    h = hashlib.sha256()
    h.update(f"{model}:{voice}:{rate}:{payload_str}".encode("utf-8"))
    return h.hexdigest()[:24]

def get_cached_audio(cache_key: str, ext: str = "mp3") -> Optional[Tuple[bytes, float, List[Dict[str, Any]]]]:
    audio_path = STORAGE_CACHE_DIR / f"{cache_key}.{ext}"
    meta_path = STORAGE_CACHE_DIR / f"{cache_key}.json"

    if audio_path.exists() and meta_path.exists():
        try:
            with open(audio_path, "rb") as fa:
                audio_bytes = fa.read()
            with open(meta_path, "r", encoding="utf-8") as fm:
                meta = json.load(fm)
            return audio_bytes, meta.get("duration", 0.0), meta.get("words", [])
        except Exception:
            return None
    return None

def save_cached_audio(cache_key: str, audio_bytes: bytes, duration: float, words: List[Dict[str, Any]], ext: str = "mp3"):
    audio_path = STORAGE_CACHE_DIR / f"{cache_key}.{ext}"
    meta_path = STORAGE_CACHE_DIR / f"{cache_key}.json"
    try:
        with open(audio_path, "wb") as fa:
            fa.write(audio_bytes)
        with open(meta_path, "w", encoding="utf-8") as fm:
            json.dump({"duration": duration, "words": words}, fm, ensure_ascii=False)
    except Exception:
        pass
