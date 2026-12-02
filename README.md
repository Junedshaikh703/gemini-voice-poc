# Gemini TTS & STT — Standalone Proof of Concept

A standalone web application and evaluation harness exploring Google's latest **Gemini Text-to-Speech (TTS)** and **Gemini Speech-to-Text (STT)** models using the official `google-genai` Python SDK (`v1beta` Interactions API).

> **Note:** This is an independent POC and does not modify or integrate with any other repository.

---

## 1. Research Summary: Latest Gemini TTS & STT Models (Verified Dec 2026)

### Active Official Models

| Category | Model ID | Status | Key Capabilities |
| :--- | :--- | :--- | :--- |
| **TTS (Flagship)** | `gemini-3.8-flash-tts` | **GA** (Sept 2026) | Studio-grade expressiveness, acting nuance, 132 languages (including Hindi & Indian English), 30 prebuilt voices + Extended Voice Library, multi-speaker dialogues, inline vocal tags (`<laugh>`, `<sigh>`, `<short pause>`), SynthID watermark. |
| **TTS (Fast / Low-Cost)** | `gemini-3.8-flash-lite-tts` | **GA** (Sept 2026) | High throughput, lower cost for voice agents, dubbing, and bulk narration. |
| **STT (Batch / Pre-recorded)** | `gemini-3.5-transcribe` | **Active** (Aug 2026) | Dedicated ASR model via Interactions API: 85+ languages, native Hindi/English/Hinglish code-switching, `verbatim` & `smart` modes, word-level timestamps, speaker diarization (up to 3 speakers), custom vocabulary (up to 1,000 terms). |
| **STT (Real-Time Streaming)** | `gemini-3.5-transcribe-live` | **Active** | Low-latency WebSocket streaming STT via the Gemini Live API (16-bit PCM streams). |
| **Multimodal Audio (Comparison)** | `gemini-3.5-flash` | **Active** | General multimodal model for transcription combined with translation, summarization, or custom prompts. |

> **Deprecation Notice:** Earlier preview TTS models (`gemini-2.5-flash-preview-tts`, `gemini-3.1-flash-tts`, `gemini-3.1-flash-tts-preview`) are deprecated with a scheduled shutdown date of **December 18, 2026**. Google recommends migrating to `gemini-3.8-flash-tts` or `gemini-3.8-flash-lite-tts`.

### Dedicated TTS/STT vs. Speech-to-Speech (Gemini Live API)

| Dimension | Dedicated TTS & STT (`3.8-flash-tts` / `3.5-transcribe`) | Gemini Live API (`gemini-3.8-live`) |
| :--- | :--- | :--- |
| **Architecture** | Modular unidirectional pipelines (Text → Audio, Audio → Text) | End-to-end bidirectional native audio over WebSockets |
| **Best For** | Exact script recitation, narration, podcasts, meeting/call transcription with diarization & word timestamps | Real-time conversational voice agents with VAD, barge-in interruptions, and live tool calling |
| **Control** | Verbatim script fidelity, `speech_metadata` styles, exact timestamps & diarization | Fluid turn-taking, affective dialog, ultra-low conversational latency |

### Official Pricing Snapshot (Google AI Developer Docs)

- **`gemini-3.8-flash-tts`**: \$0.50 / 1M input text tokens, \$9.00 / 1M output audio tokens (introductory rate through Dec 31, 2026; standard rate \$1.00 / \$18.00 from Jan 1, 2027).
- **`gemini-3.8-flash-lite-tts`**: \$0.50 / 1M input text tokens, \$6.00 / 1M output audio tokens (through Dec 31, 2026; \$12.00 output from Jan 1, 2027).
- **`gemini-3.5-transcribe`**: \$2.00 / 1M input audio tokens (~25 tokens/sec ≈ \$0.003/min) + \$12.00 / 1M output text tokens (~175 tokens/min ≈ \$0.002/min) → **~\$0.005/min blended**. Free tier available in Google AI Studio with standard rate limits.

### Important API Constraints

1. **`v1beta` Required:** `gemini-3.8-flash-tts`, `gemini-3.8-flash-lite-tts`, and `gemini-3.5-transcribe` require `http_options={"api_version": "v1beta"}`.
2. **TTS Style Prompting:** Keep text strictly verbatim; pass emotion/pace directions in `speech_metadata.style` and use angle-bracket vocal events (`<laugh>`, `<sigh>`, `<short pause>`, `<breath>`, `<cough>`) for point-in-time non-speech cues.
3. **STT Mode Constraints:**
   - `smart` mode (auto filler removal & punctuation cleanup) cannot be combined with `diarization_mode` or `timestamp_granularities`.
   - `custom_vocabulary` cannot be combined with `diarization_mode` or `timestamp_granularities`.
   - Audio duration limit for `gemini-3.5-transcribe`: **1 hour** standard, **30 minutes** with diarization or word timestamps.
   - Inline base64 audio limit: ~14 MB raw (~20 MB request). Larger files automatically use the Gemini Files API (`client.files.upload`).

---

## 2. Project Structure

```text
gemini-voice-poc/
├── app.py                  # Flask backend serving UI & /api/config, /api/tts, /api/stt, /api/voices/extended
├── gemini_client.py        # Official google-genai v1beta wrapper (Interactions API, Files API fallback, cost tracking)
├── voices.py               # 30 prebuilt studio voices, model metadata, styles, pace options & Hindi/English/Hinglish presets
├── templates/
│   └── index.html          # Clean two-panel TTS & STT Studio interface
├── static/
│   ├── styles.css          # Responsive dark UI stylesheet
│   └── app.js              # Interactive TTS controls, browser 16kHz WAV mic recorder, clickable word timestamps
├── tests/
│   ├── test_app_smoke.py   # Offline Flask + google-genai 3.6.1 Pydantic schema contract tests
│   └── test_live_api.py    # Live API evaluation suite (English, Hindi, Hinglish, Multi-speaker, Diarization, Timestamps)
├── .env.example            # Environment variable template
├── requirements.txt        # Python dependencies
└── README.md
```

---

## 3. Setup & Running the POC

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- A **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey)

### Step 1: Install Dependencies
```powershell
cd gemini-voice-poc
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Step 2: Configure API Key
Copy `.env.example` to `.env` and add your key (never commit `.env`):
```powershell
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY=your_actual_key
```
*(Alternatively, you can start the app without `.env` and enter a temporary session key in the top-right bar of the web UI; it is sent only per-request via `X-Gemini-Api-Key` and never saved to disk.)*

### Step 3: Run the Web Application
```powershell
.\.venv\Scripts\python.exe app.py
```
Open **http://127.0.0.1:5050** in Chrome or Edge (localhost allows microphone access for live STT recording).

---

## 4. Running Tests

### Offline Smoke & SDK Contract Tests (No API Key Required)
```powershell
.\.venv\Scripts\python.exe tests\test_app_smoke.py
```

### Live API Evaluation Suite (Requires `GEMINI_API_KEY`)
```powershell
.\.venv\Scripts\python.exe tests\test_live_api.py
```
This generates English, Hindi, Hinglish, Flash-Lite, and Multi-Speaker audio clips into `test_outputs/`, runs round-trip transcription with `gemini-3.5-transcribe` (verbatim, smart, word timestamps, speaker diarization, custom vocabulary), and saves measured latency, token counts, and transcripts to `test_outputs/evaluation_results.json`.

---

## 5. Actual Live Testing & Evaluation Results

All tests below were executed live on **December 2, 2026** using `tests/test_live_api.py` (11/11 live API cases passed, plus `tests/test_app_smoke.py` and `client.voices.list()`). Generated audio samples and JSON logs are saved in `test_outputs/`.

### Live TTS Benchmarks (Output: 24 kHz, 16-bit Mono PCM WAV)

| Test Case | Model | Voice / Mode | Audio Duration | Latency | Real-Time Factor | Tokens (In / Out) | Est. Cost (USD) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| English Cheerful + Vocal Tags (`<short pause>`, `<laugh>`) | `gemini-3.8-flash-tts` | `Sulafat` (Single) | 7.98 s | 6,615 ms | 0.83x | 29 / 200 | \$0.001815 |
| English News Fast Pace | `gemini-3.8-flash-lite-tts` | `Puck` (Single) | 8.58 s | 5,554 ms | 0.65x | 32 / 215 | \$0.001306 |
| Hindi Devanagari Narration (`hi-IN`) | `gemini-3.8-flash-tts` | `Kore` (Single) | 10.63 s | 6,493 ms | 0.61x | 33 / 266 | \$0.002411 |
| Hinglish Code-Switched Casual | `gemini-3.8-flash-tts` | `Achird` (Auto) | 7.03 s | 6,114 ms | 0.87x | 28 / 176 | \$0.001598 |
| Multi-Speaker Hinglish Podcast | `gemini-3.8-flash-tts` | `Puck` + `Aoede` | 11.68 s | 7,075 ms | 0.61x | 38 / 292 | \$0.002647 |

### Live STT Benchmarks (Round-Trip on Generated Audio)

| Test Case | Model | Features Tested | Latency | Word Timestamps | Tokens (In / Out) | Est. Cost (USD) | Transcript Result |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| English Verbatim | `gemini-3.5-transcribe` | `verbatim` + word timestamps | 4,044 ms | 17 words | 201 / 21 | \$0.000654 | 100% exact word-for-word match |
| Hindi Devanagari | `gemini-3.5-transcribe` | `verbatim` + `language_codes=["hi-IN"]` + timestamps | 3,485 ms | 24 words | 267 / 29 | \$0.000882 | Accurate Devanagari (`परीक्षण`, `स्पष्ट`, `स्वाभाविक`); brand `Google` kept in Latin |
| Hinglish + Vocab | `gemini-3.5-transcribe` | `custom_vocabulary=["Bengaluru", "Vertex AI"]` | 3,791 ms | N/A (API rule) | 177 / 28 | \$0.000690 | Exact spelling of `Bengaluru` & `Vertex AI`; smooth Romanized Hinglish |
| Multi-Speaker Hinglish | `gemini-3.5-transcribe` | `diarization_mode="speaker"` + timestamps | 3,745 ms | 25 words (diarized) | 293 / 34 | \$0.000994 | Cleanly separated speaker turns and mixed Hindi/English (`Gemini TTS`) |
| English Smart Mode | `gemini-3.5-transcribe` | `mode="smart"` | 3,642 ms | N/A (API rule) | 201 / 21 | \$0.000654 | Cleanly punctuated prose |
| Hindi Multimodal Comparison | `gemini-3.5-flash-lite` | `generate_content` audio part | 2,852 ms | None | 304 / 30 | \$0.000121 | Fast & low-cost Devanagari transcription without timestamps/diarization |

- **Extended Voices API (`client.voices.list()`):** Verified live — returned 50 voices in **1,630 ms**.
- **Audio Token Rate Verified:** Observed output/input audio tokens consistently matched **~25 tokens/second** (e.g., 200 tokens for 7.98 s WAV).

---

## 6. Key Capabilities, Limitations & Potential Use Cases

### Observed Strengths
- **Expressive, Low-Drift TTS:** `gemini-3.8-flash-tts` handles Hindi Devanagari, Indian English, Hinglish code-switching, vocal cues (`<laugh>`, `<short pause>`), and multi-speaker turn-taking reliably at 24 kHz studio clarity.
- **Faster-Than-Real-Time Synthesis:** Every clip generated faster than its playback duration (0.61x–0.87x real-time); `gemini-3.8-flash-lite-tts` cut latency and cost (~28% cheaper per output token).
- **Accurate Multilingual & Hinglish STT:** `gemini-3.5-transcribe` preserved Hindi Devanagari, Romanized Hinglish, and domain terms (`Bengaluru`, `Vertex AI`) with 3.5–4.0 s round-trip latency and ~\$0.0007–\$0.001 per short clip.

### Observed Limitations & Real-World API Gotchas
1. **SDK vs. Server Parameter Mismatch:** `google-genai 3.6.1` exposes `language_hints` in `TranscriptionConfig`, but the live `gemini-3.5-transcribe` server rejects it with `400 Unknown parameter 'language_hints'`. Use **`language_codes`** (e.g., `["hi-IN"]`) instead.
2. **STT Feature Mutual Exclusivity:** `smart` mode and `custom_vocabulary` cannot be combined with `diarization_mode` or `timestamp_granularities`.
3. **Script Choice in Hinglish:** Depending on the dominant language ratio in an utterance, `gemini-3.5-transcribe` may output Hinglish in either Romanized Hindi or Devanagari mixed with English words.
4. **Non-Streaming Unary Latency:** Unary TTS requests take ~5.5–7.1 s for 7–11 s clips (suitable for pre-generated audio; use streaming TTS or `gemini-3.8-live` for sub-second interactive voice agents).
5. **Subjective Audio Quality Note:** Automated verification confirmed 24 kHz mono PCM integrity and round-trip STT intelligibility; subjective listening for subtle accent/emotional nuance should be checked directly in the web UI or via the WAV files in `test_outputs/`.

### Potential Use Cases
- **Multilingual Voice Assistants & IVR (India/Global):** Hindi, English, and Hinglish narration/support using `gemini-3.8-flash-lite-tts` + `gemini-3.5-transcribe-live`.
- **Podcasts, E-Learning & Audiobooks:** Multi-speaker scripts with expressive acting via `gemini-3.8-flash-tts`.
- **Meeting & Call Analytics:** Diarized, word-timestamped transcripts with domain vocabulary biasing via `gemini-3.5-transcribe`.
- **Content Indexing & Voice Notes:** Clean disfluency-free summaries via `smart` mode or `gemini-3.5-flash-lite`.

