"""Offline smoke & SDK contract tests for the Gemini TTS & STT POC."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from google.genai import interactions as it
import app as poc_app


def run_smoke_tests() -> None:
    client = poc_app.app.test_client()

    # 1. Index HTML and static assets
    res_idx = client.get("/")
    assert res_idx.status_code == 200, f"GET / failed: {res_idx.status_code}"
    assert b"Gemini TTS &amp; STT Studio" in res_idx.data

    res_css = client.get("/static/styles.css")
    assert res_css.status_code == 200
    res_js = client.get("/static/app.js")
    assert res_js.status_code == 200

    # 2. Config endpoint
    res_cfg = client.get("/api/config")
    assert res_cfg.status_code == 200
    cfg = res_cfg.get_json()
    assert len(cfg["voices"]) == 30, f"Expected 30 voices, got {len(cfg['voices'])}"
    assert cfg["tts_models"][0]["id"] == "gemini-3.8-flash-tts"
    assert cfg["stt_models"][0]["id"] == "gemini-3.5-transcribe"

    # 3. Validation error handling when missing inputs
    res_tts_empty = client.post("/api/tts", json={"text": ""})
    assert res_tts_empty.status_code == 400

    res_stt_empty = client.post("/api/stt", data={})
    assert res_stt_empty.status_code == 400

    # 4. Exact google-genai 3.6.1 Interactions Pydantic schema validations
    g_single = it.GenerationConfig.model_validate(
        {"speech_config": [{"voice": "Sulafat", "language": "hi-IN"}]}
    )
    g_multi = it.GenerationConfig.model_validate(
        {
            "speech_config": {
                "speakers": [
                    {"speaker": "Aarav", "voice": "Puck"},
                    {"speaker": "Meera", "voice": "Aoede"},
                ]
            }
        }
    )
    fmt = it.AudioResponseFormat.model_validate({"type": "audio", "mime_type": "audio/wav"})
    g_stt_verbatim = it.GenerationConfig.model_validate(
        {
            "transcription_config": {
                "mode": {
                    "type": "verbatim",
                    "diarization_mode": "speaker",
                    "timestamp_granularities": ["word"],
                },
                "language_codes": ["hi-IN", "en-IN"],
            }
        }
    )
    g_stt_vocab = it.GenerationConfig.model_validate(
        {
            "transcription_config": {
                "mode": {"type": "verbatim"},
                "custom_vocabulary": ["Bengaluru", "Vertex AI"],
            }
        }
    )
    g_stt_smart = it.GenerationConfig.model_validate(
        {"transcription_config": {"mode": {"type": "smart"}}}
    )

    print("ALL FLASK SMOKE TESTS & GOOGLE-GENAI 3.6.1 SCHEMA VALIDATIONS PASSED!")
    print("  Single TTS config:", g_single.model_dump(exclude_none=True))
    print("  Multi TTS config:", g_multi.model_dump(exclude_none=True))
    print("  Audio format:", fmt.model_dump(exclude_none=True))
    print("  STT Verbatim config:", g_stt_verbatim.model_dump(exclude_none=True))
    print("  STT Vocab config:", g_stt_vocab.model_dump(exclude_none=True))
    print("  STT Smart config:", g_stt_smart.model_dump(exclude_none=True))


if __name__ == "__main__":
    run_smoke_tests()
