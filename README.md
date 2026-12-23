# 🎙️ Audio Engine — Universal Speech & Audio Microservice

High-performance, standalone FastAPI audio engine providing text-to-speech synthesis, acoustic word-level karaoke timestamps, and multi-actor drama voicing with automatic intelligent routing and graceful zero-cost fallback.

---

## ⚡ Core Engine Features

1. **Fish Audio S3 Pro (Free Flagship Voice):**
   - Single-voice narration, educational explainers, and podcasts.
   - 100% Free via OpenRouter (`fish-audio/s3-pro:free`).

2. **Google Gemini 3.8 Flash TTS (Multi-Actor Drama):**
   - Natural acting with emotional direction for mythological kathas, screenplays, and horror stories.
   - Multi-speaker turns in a single master take (`google/gemini-3.8-flash-tts`).

3. **Microsoft Edge-TTS (Local Zero-Cost Fallback):**
   - Native millisecond-level `WordBoundary` timestamps.
   - 100% offline fallback when cloud APIs are unreachable.

4. **Acoustic Pause-Weighted Aligner:**
   - Computes exact word timestamps (`words: [{w, off, dur}]`) for 2D/3D video subtitle and karaoke synchronization.

5. **SHA-256 Audio Cache:**
   - Content-addressable disk cache returns identical audio requests in 0ms without hitting external APIs.

6. **FFmpeg Conversion:**
   - High-speed WAV to 320kbps MP3 conversion.

---

## 🚀 Quick Deployment on Render

1. Go to [dashboard.render.com](https://dashboard.render.com/) and click **New +** -> **Web Service**.
2. Select your repository: `Ayushyadav233/Audio-engine-`.
3. Configure settings:
   - **Environment:** `Docker`
   - **Plan:** `Free`
   - **Environment Variables:**
     - `OPENROUTER_API_KEY`: `your-openrouter-key`
4. Click **Deploy Web Service**!

---

## 📡 API Endpoints

### 1. `POST /v1/tts/timed-words` (For 2D & 3D Video)
Generates audio and word-level timestamps:
```json
{
  "text": "रात के ठीक बारह बजे आख़िरी ट्रेन रुकी।",
  "model": "auto"
}
```
**Response:**
```json
{
  "audioUrl": "/v1/audio/cache/abc123.mp3",
  "duration": 3.42,
  "words": [
    { "w": "रात", "off": 0.05, "dur": 0.42 },
    { "w": "के", "off": 0.48, "dur": 0.18 }
  ]
}
```

### 2. `POST /v1/tts/synthesize` (For Stories & Dialogues)
Generates single or multi-character speech:
```json
{
  "turns": [
    { "text": "स्टेशन खाली था...", "voice": "Charon", "instructions": "गंभीर सस्पेंस" },
    { "text": "बेटा ट्रेन में मत चढ़ना!", "voice": "Kore", "instructions": "कांपती बूढ़ी औरत" }
  ],
  "model": "auto"
}
```
Returns binary MP3/WAV audio stream.

### 3. `GET /health`
Returns service status and active models.
