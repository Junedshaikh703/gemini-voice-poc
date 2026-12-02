"""Standalone Flask web application demonstrating Google's Gemini TTS & STT models."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from gemini_client import generate_speech, list_extended_voices, transcribe_audio
from voices import (
    DEMO_PRESETS,
    PACE_OPTIONS,
    PREBUILT_VOICES,
    STT_MODELS,
    STYLE_PRESETS,
    TTS_MODELS,
    VOCAL_CUES,
)

_APP_DIR = Path(__file__).resolve().parent
load_dotenv(_APP_DIR / ".env")
load_dotenv(_APP_DIR.parent / ".env")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB upload cap


def _get_session_api_key() -> str:
    return (request.headers.get("X-Gemini-Api-Key") or "").strip()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/config", methods=["GET"])
def api_config():
    has_env_key = bool((os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip())
    return jsonify(
        {
            "has_env_key": has_env_key,
            "tts_models": TTS_MODELS,
            "stt_models": STT_MODELS,
            "voices": PREBUILT_VOICES,
            "style_presets": STYLE_PRESETS,
            "pace_options": PACE_OPTIONS,
            "vocal_cues": VOCAL_CUES,
            "demo_presets": DEMO_PRESETS,
        }
    )


@app.route("/api/voices/extended", methods=["GET"])
def api_extended_voices():
    try:
        voices = list_extended_voices(api_key=_get_session_api_key())
        return jsonify({"voices": voices, "count": len(voices)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/tts", methods=["POST"])
def api_tts():
    try:
        data = request.get_json(force=True, silent=False) or {}
        model = data.get("model", "gemini-3.8-flash-tts")
        mode = data.get("mode", "single")
        text = data.get("text", "")
        voice = data.get("voice", "Sulafat")
        style_text = (data.get("style") or "").strip()
        pace_modifier = (data.get("pace_modifier") or "").strip()
        language = (data.get("language") or "").strip()
        mime_type = data.get("mime_type", "audio/wav")
        turns = data.get("turns") or []
        speakers = data.get("speakers") or []

        combined_style = ", ".join(part for part in [style_text, pace_modifier] if part)

        result = generate_speech(
            model=model,
            mode=mode,
            text=text,
            voice=voice,
            style=combined_style,
            language=language,
            mime_type=mime_type,
            turns=turns,
            speakers=speakers,
            api_key=_get_session_api_key(),
        )
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"TTS generation failed: {exc}"}), 500


@app.route("/api/stt", methods=["POST"])
def api_stt():
    try:
        if "audio" not in request.files:
            return jsonify({"error": "No audio file provided (expected form field 'audio')."}), 400

        file = request.files["audio"]
        audio_bytes = file.read()
        if not audio_bytes:
            return jsonify({"error": "Uploaded audio file is empty."}), 400

        model = request.form.get("model", "gemini-3.5-transcribe")
        mode = request.form.get("mode", "verbatim")
        diarization = request.form.get("diarization", "false").lower() == "true"
        word_timestamps = request.form.get("word_timestamps", "false").lower() == "true"

        raw_vocab = request.form.get("custom_vocabulary", "")
        custom_vocabulary = [t.strip() for t in raw_vocab.split(",") if t.strip()]

        raw_hints = request.form.get("language_hints", "")
        language_hints = [h.strip() for h in raw_hints.split(",") if h.strip()]

        multimodal_prompt = request.form.get("multimodal_prompt", "")

        result = transcribe_audio(
            audio_bytes=audio_bytes,
            filename=file.filename or "audio.wav",
            mime_type=file.mimetype,
            model=model,
            mode=mode,
            diarization=diarization,
            word_timestamps=word_timestamps,
            custom_vocabulary=custom_vocabulary,
            language_hints=language_hints,
            multimodal_prompt=multimodal_prompt,
            api_key=_get_session_api_key(),
        )
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"STT transcription failed: {exc}"}), 500


if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5050"))
    print(f"Starting Gemini TTS & STT POC at http://{host}:{port}")
    app.run(host=host, port=port, debug=False)
