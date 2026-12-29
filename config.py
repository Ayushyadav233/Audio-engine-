import os
from pathlib import Path

# Base Paths
SERVICE_DIR = Path(__file__).resolve().parent
ROOT_DIR = SERVICE_DIR.parent.parent
STORAGE_CACHE_DIR = SERVICE_DIR / "storage" / "cache"
STORAGE_CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Helper to read .env
def load_root_env():
    cands = [
        SERVICE_DIR / ".env",
        ROOT_DIR / ".env",
        ROOT_DIR / "unified-ai-platform-prompt" / ".env.local"
    ]
    for env_file in cands:
        if env_file.exists():
            with open(env_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip("'\"")
                        if k and k not in os.environ:
                            os.environ[k] = v

load_root_env()

# Configuration
PORT = int(os.getenv("PORT", os.getenv("AUDIO_SERVICE_PORT", "8005")))
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_URL = "https://openrouter.ai/api/v1/audio/speech"
# Google-direct Gemini TTS (preferred when configured: OpenRouter audio route
# for this model currently returns 402 weight_exceeds_budget reservations).
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GOOGLE_TTS_URL = "https://generativelanguage.googleapis.com/v1beta"

# Targeted Models
MODEL_FISH_FREE = "fish-audio/s3-pro:free"
VOICE_FISH_DEFAULT = "933563129e564b19a115bedd57b7406a"

MODEL_GEMINI_TTS = "google/gemini-3.8-flash-tts"
MODEL_EDGE_FALLBACK = "microsoft/edge-tts-free"

DEFAULT_EDGE_VOICE = "hi-IN-MadhurNeural"
