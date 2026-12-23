import subprocess
import tempfile
import os
import json
from pathlib import Path

def get_audio_duration(audio_bytes: bytes, ext: str = "mp3") -> float:
    """Probes the exact duration in seconds of audio bytes using ffprobe."""
    with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as f:
        f.write(audio_bytes)
        tmp_path = f.name

    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            tmp_path
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        dur = float(res.stdout.strip())
        return round(dur, 3)
    except Exception:
        # Fallback approximation: 16-bit 24kHz mono wav is ~48000 bytes/sec, 128kbps mp3 is ~16000 bytes/sec
        if ext == "wav":
            return round(max(0.5, len(audio_bytes) / 48000.0), 3)
        return round(max(0.5, len(audio_bytes) / 16000.0), 3)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

def convert_wav_to_mp3(wav_bytes: bytes, bitrate: str = "320k") -> bytes:
    """Converts WAV bytes to high-quality MP3 bytes via ffmpeg."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f_in:
        f_in.write(wav_bytes)
        in_path = f_in.name

    out_path = in_path.replace(".wav", ".mp3")
    try:
        cmd = [
            "ffmpeg", "-y", "-i", in_path,
            "-b:a", bitrate, "-ar", "44100",
            out_path
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        with open(out_path, "rb") as f_out:
            return f_out.read()
    finally:
        for p in (in_path, out_path):
            try:
                if os.path.exists(p):
                    os.remove(p)
            except OSError:
                pass
