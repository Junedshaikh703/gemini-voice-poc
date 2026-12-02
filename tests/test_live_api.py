"""Automated live API test & evaluation script for Gemini TTS and STT.

Requires GEMINI_API_KEY in environment or .env file.
Generates sample audio clips in test_outputs/ and runs round-trip STT evaluation
across English, Hindi, Hinglish, emotional styles, speaking speeds, multi-speaker
dialogue, speaker diarization, word timestamps, smart mode, and custom vocabulary.
"""

from __future__ import annotations

import base64
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gemini_client import generate_speech, transcribe_audio

load_dotenv(ROOT / ".env")
load_dotenv(ROOT.parent / ".env")

OUT_DIR = ROOT / "test_outputs"
OUT_DIR.mkdir(exist_ok=True)


def save_audio(b64_data: str, filename: str) -> Path:
    path = OUT_DIR / filename
    path.write_bytes(base64.b64decode(b64_data))
    return path


def run_suite() -> int:
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        print("ERROR: GEMINI_API_KEY is not set. Add it to .env or your environment before running live tests.")
        return 2

    report = {"tts": [], "stt": []}

    tts_cases = [
        {
            "name": "en_flash_cheerful",
            "model": "gemini-3.8-flash-tts",
            "mode": "single",
            "voice": "Sulafat",
            "language": "en-US",
            "style": "cheerful, warm, and friendly, at a natural speaking pace",
            "text": "Welcome to the Gemini Voice Proof of Concept! <short pause> Notice how naturally the phrasing flows. <laugh> Pretty impressive, right?",
        },
        {
            "name": "en_lite_fast",
            "model": "gemini-3.8-flash-lite-tts",
            "mode": "single",
            "voice": "Puck",
            "language": "en-US",
            "style": "crisp news anchor, spoken quickly and energetically",
            "text": "Breaking tech update: Google's Gemini 3.8 Flash-Lite TTS delivers fast, low-cost speech synthesis for high-volume voice pipelines.",
        },
        {
            "name": "hi_narrative",
            "model": "gemini-3.8-flash-tts",
            "mode": "single",
            "voice": "Kore",
            "language": "hi-IN",
            "style": "clear, warm Hindi narration, spoken slowly and clearly",
            "text": "नमस्ते! आज हम गूगल के नए जेमिनी टेक्स्ट-टू-स्पीच मॉडल का परीक्षण कर रहे हैं। इसकी आवाज़ बहुत ही स्पष्ट और स्वाभाविक है।",
        },
        {
            "name": "hinglish_casual",
            "model": "gemini-3.8-flash-tts",
            "mode": "single",
            "voice": "Achird",
            "language": "",
            "style": "friendly Indian conversational tone, brisk pace",
            "text": "Hey team, आज की meeting का agenda simple है। पहले हम Bengaluru client का demo review करेंगे, फिर Vertex AI deployment finalize करेंगे।",
        },
        {
            "name": "multi_speaker_dialogue",
            "model": "gemini-3.8-flash-tts",
            "mode": "multi",
            "language": "",
            "speakers": [
                {"speaker": "Aarav", "voice": "Puck"},
                {"speaker": "Meera", "voice": "Aoede"},
            ],
            "turns": [
                {
                    "speaker": "Aarav",
                    "style": "upbeat podcast host",
                    "text": "Welcome back everyone! Meera, तुमने नया Gemini TTS try किया क्या?",
                },
                {
                    "speaker": "Meera",
                    "style": "excited and conversational",
                    "text": "हाँ Aarav, अभी test किया! <laugh> Multi-speaker dialogue और Hindi pronunciation बहुत natural है।",
                },
            ],
        },
    ]

    generated_files = {}

    print("=== Phase 2: Running Live TTS Tests ===")
    for case in tts_cases:
        print(f"-> TTS: {case['name']} ({case['model']})...", end=" ", flush=True)
        try:
            res = generate_speech(
                model=case["model"],
                mode=case["mode"],
                text=case.get("text", ""),
                voice=case.get("voice", "Sulafat"),
                style=case.get("style", ""),
                language=case.get("language", ""),
                turns=case.get("turns"),
                speakers=case.get("speakers"),
                mime_type="audio/wav",
            )
            fname = f"{case['name']}.{res['extension']}"
            path = save_audio(res["audio_base64"], fname)
            generated_files[case["name"]] = (path, res["mime_type"])
            entry = {
                "name": case["name"],
                "model": res["model"],
                "latency_ms": res["latency_ms"],
                "bytes": res["audio_bytes_len"],
                "usage": res["usage"],
                "file": str(path),
                "ok": True,
            }
            report["tts"].append(entry)
            print(f"OK ({res['latency_ms']} ms, {res['audio_bytes_len']} bytes)")
        except Exception as exc:
            report["tts"].append({"name": case["name"], "ok": False, "error": str(exc)})
            print(f"FAIL: {exc}")

    print("\n=== Phase 3: Running Live STT Tests (Round-Trip) ===")
    stt_cases = [
        {
            "name": "stt_en_verbatim_timestamps",
            "source": "en_flash_cheerful",
            "model": "gemini-3.5-transcribe",
            "mode": "verbatim",
            "diarization": False,
            "word_timestamps": True,
        },
        {
            "name": "stt_hi_verbatim",
            "source": "hi_narrative",
            "model": "gemini-3.5-transcribe",
            "mode": "verbatim",
            "diarization": False,
            "word_timestamps": True,
            "language_hints": ["hi-IN"],
        },
        {
            "name": "stt_hinglish_vocab",
            "source": "hinglish_casual",
            "model": "gemini-3.5-transcribe",
            "mode": "verbatim",
            "diarization": False,
            "word_timestamps": False,
            "custom_vocabulary": ["Bengaluru", "Vertex AI"],
        },
        {
            "name": "stt_multi_diarization",
            "source": "multi_speaker_dialogue",
            "model": "gemini-3.5-transcribe",
            "mode": "verbatim",
            "diarization": True,
            "word_timestamps": True,
        },
        {
            "name": "stt_en_smart_mode",
            "source": "en_flash_cheerful",
            "model": "gemini-3.5-transcribe",
            "mode": "smart",
            "diarization": False,
            "word_timestamps": False,
        },
        {
            "name": "stt_hi_multimodal_lite",
            "source": "hi_narrative",
            "model": "gemini-3.5-flash-lite",
            "mode": "verbatim",
            "diarization": False,
            "word_timestamps": False,
        },
    ]

    for sc in stt_cases:
        src = generated_files.get(sc["source"])
        if not src:
            print(f"-> STT: {sc['name']} SKIPPED (source audio missing)")
            continue
        path, mime = src
        print(f"-> STT: {sc['name']} ({sc['model']})...", end=" ", flush=True)
        try:
            res = transcribe_audio(
                audio_bytes=path.read_bytes(),
                filename=path.name,
                mime_type=mime,
                model=sc["model"],
                mode=sc["mode"],
                diarization=sc["diarization"],
                word_timestamps=sc["word_timestamps"],
                custom_vocabulary=sc.get("custom_vocabulary"),
                language_hints=sc.get("language_hints"),
            )
            entry = {
                "name": sc["name"],
                "model": res["model"],
                "latency_ms": res["latency_ms"],
                "transcript": res["transcript"],
                "word_count": len(res["words"]),
                "segment_count": len(res["segments"]),
                "usage": res["usage"],
                "ok": True,
            }
            report["stt"].append(entry)
            print(f"OK ({res['latency_ms']} ms) -> {res['transcript'][:90]}")
        except Exception as exc:
            report["stt"].append({"name": sc["name"], "ok": False, "error": str(exc)})
            print(f"FAIL: {exc}")

    report_path = OUT_DIR / "evaluation_results.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved full evaluation report to {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_suite())
