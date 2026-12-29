from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

@dataclass
class TtsTurn:
    text: str
    voice: Optional[str] = "Charon"
    instructions: Optional[str] = None

@dataclass
class TimedWord:
    w: str
    off: float
    dur: float

@dataclass
class TtsResponse:
    audio_bytes: bytes
    content_type: str
    duration: float
    model_used: str
    words: List[Dict[str, Any]] = field(default_factory=list)
    fallback_reason: str = ""  # why primary provider failed (if any)
