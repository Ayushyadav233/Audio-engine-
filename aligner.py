import re
from typing import List, Dict, Any

def align_words_to_duration(text: str, total_duration: float) -> List[Dict[str, Any]]:
    """
    Computes precise, natural word-level timestamps (off, dur) for speech
    where the total duration is known (e.g. Fish Audio, Gemini Flash speech).
    Accounts for character lengths and punctuation pauses (., ।, ,, …).
    """
    clean_text = text.strip()
    if not clean_text or total_duration <= 0:
        return []

    tokens = clean_text.split()
    if not tokens:
        return []

    # Analyze pause weights and character lengths
    pause_weights = []
    char_weights = []

    for token in tokens:
        # Check punctuation pause
        pause = 0.0
        if re.search(r"[…\.\.\.]", token):
            pause = 0.45
        elif re.search(r"[।!?]", token):
            pause = 0.35
        elif re.search(r"[,;:-]", token):
            pause = 0.18
        pause_weights.append(pause)

        # Character length (strip non-word characters for duration weight)
        clean_word = re.sub(r"[^\w\u0900-\u097F]", "", token)
        char_weights.append(max(2, len(clean_word)))

    total_pause_allocated = sum(pause_weights)
    # Ensure pauses do not exceed 40% of total audio duration
    if total_pause_allocated > total_duration * 0.40 and total_pause_allocated > 0:
        scale = (total_duration * 0.40) / total_pause_allocated
        pause_weights = [p * scale for p in pause_weights]
        total_pause_allocated = sum(pause_weights)

    speech_duration = max(0.2, total_duration - total_pause_allocated)
    total_char_weight = sum(char_weights)

    words = []
    current_time = 0.0

    for i, token in enumerate(tokens):
        # Calculate proportional speaking duration for this word
        weight_ratio = char_weights[i] / total_char_weight
        word_speech_dur = speech_duration * weight_ratio
        
        words.append({
            "w": token,
            "off": round(current_time, 3),
            "dur": round(word_speech_dur, 3),
        })

        # Advance timeline by word speech duration + trailing pause
        current_time += word_speech_dur + pause_weights[i]

    return words
