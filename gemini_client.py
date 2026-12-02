"""Clean wrapper around Google's official google-genai SDK (v1beta) for Gemini TTS and STT."""

from __future__ import annotations

import base64
import os
import tempfile
import time
from typing import Any, Dict, List, Optional

from google import genai
from google.genai import types

from voices import STT_MODELS, TTS_MODELS

# Inline binary audio payload limit for Interactions API is ~14 MB raw (~20 MB base64).
INLINE_AUDIO_LIMIT_BYTES = 13 * 1024 * 1024

TTS_MODEL_RATES = {m["id"]: m for m in TTS_MODELS}
STT_MODEL_RATES = {m["id"]: m for m in STT_MODELS}

AUDIO_EXTENSION_MAP = {
    "audio/wav": "wav",
    "audio/mp3": "mp3",
    "audio/mpeg": "mp3",
    "audio/ogg_opus": "ogg",
    "audio/ogg": "ogg",
    "audio/webm": "webm",
    "audio/flac": "flac",
    "audio/aac": "aac",
    "audio/m4a": "m4a",
    "audio/l16": "pcm",
}


def resolve_api_key(override_key: Optional[str] = None) -> str:
    """Resolve API key from request override or environment variables."""
    key = (override_key or "").strip()
    if key:
        return key
    key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    if not key:
        raise ValueError(
            "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in .env (or environment) "
            "or enter a temporary session API key in the top bar."
        )
    return key


def create_client(api_key: Optional[str] = None) -> genai.Client:
    """Create a v1beta GenAI client (required for Gemini 3.8 TTS and 3.5 Transcribe)."""
    resolved = resolve_api_key(api_key)
    return genai.Client(api_key=resolved, http_options={"api_version": "v1beta"})


def _extract_usage(interaction: Any, rates: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Extract token counts and calculate approximate USD cost."""
    usage = getattr(interaction, "usage", None)
    input_tokens = getattr(usage, "total_input_tokens", None) or 0
    output_tokens = getattr(usage, "total_output_tokens", None) or 0
    total_tokens = getattr(usage, "total_tokens", None) or (input_tokens + output_tokens)

    estimated_cost_usd = None
    if rates and (input_tokens or output_tokens):
        in_cost = (input_tokens / 1_000_000) * rates.get("input_rate_per_1m", 0)
        out_cost = (output_tokens / 1_000_000) * rates.get("output_rate_per_1m", 0)
        estimated_cost_usd = round(in_cost + out_cost, 6)

    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "estimated_cost_usd": estimated_cost_usd,
    }


def list_extended_voices(api_key: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Fetch voices from the Gemini Voices API (/v1beta/voices)."""
    client = create_client(api_key)
    result = client.voices.list()
    items = []
    # SDK may return an iterable pager or an object with .voices
    raw_voices = getattr(result, "voices", None) if not isinstance(result, list) else result
    if raw_voices is None:
        try:
            raw_voices = list(result)
        except TypeError:
            raw_voices = []

    for v in raw_voices[:limit]:
        display_name = getattr(v, "display_name", None) or getattr(v, "name", None) or getattr(v, "id", None) or ""
        voice_id = getattr(v, "id", None) or getattr(v, "voice_id", None) or display_name
        description = getattr(v, "description", None) or ""
        if not voice_id:
            continue
        items.append({"name": voice_id, "display_name": display_name or voice_id, "description": description})
    return items


def generate_speech(
    *,
    model: str = "gemini-3.8-flash-tts",
    mode: str = "single",
    text: str = "",
    voice: str = "Sulafat",
    style: str = "",
    language: str = "",
    mime_type: str = "audio/wav",
    turns: Optional[List[Dict[str, str]]] = None,
    speakers: Optional[List[Dict[str, str]]] = None,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate single-speaker or multi-speaker audio using Gemini 3.8 TTS via Interactions API."""
    client = create_client(api_key)
    started = time.perf_counter()

    content_blocks: List[Dict[str, Any]] = []
    speech_config: Any

    if mode == "multi":
        if not turns:
            raise ValueError("Multi-speaker mode requires at least one dialogue turn.")
        if not speakers:
            raise ValueError("Multi-speaker mode requires speaker voice mappings.")

        speaker_entries = []
        for sp in speakers:
            sp_name = (sp.get("speaker") or "").strip()
            sp_voice = (sp.get("voice") or "Kore").strip()
            if not sp_name:
                continue
            entry: Dict[str, Any] = {"speaker": sp_name, "voice": sp_voice}
            if language:
                entry["language"] = language
            speaker_entries.append(entry)

        if not speaker_entries:
            raise ValueError("Provide at least one valid speaker name and voice.")

        speech_config = {"speakers": speaker_entries}

        for turn in turns:
            turn_text = (turn.get("text") or "").strip()
            turn_speaker = (turn.get("speaker") or "").strip()
            turn_style = (turn.get("style") or style or "").strip()
            if not turn_text:
                continue
            annotation: Dict[str, Any] = {
                "type": "speech_metadata",
                "speaker": turn_speaker,
            }
            if turn_style:
                annotation["style"] = turn_style
            content_blocks.append(
                {
                    "type": "text",
                    "text": turn_text,
                    "annotations": [annotation],
                }
            )
    else:
        clean_text = (text or "").strip()
        if not clean_text:
            raise ValueError("Please enter text to convert to speech.")

        block: Dict[str, Any] = {"type": "text", "text": clean_text}
        if style.strip():
            block["annotations"] = [
                {
                    "type": "speech_metadata",
                    "style": style.strip(),
                }
            ]
        content_blocks.append(block)

        single_cfg: Dict[str, Any] = {"voice": voice or "Sulafat"}
        if language:
            single_cfg["language"] = language
        speech_config = [single_cfg]

    if not content_blocks:
        raise ValueError("No non-empty text blocks to synthesize.")

    interaction = client.interactions.create(
        model=model,
        input=[{"type": "user_input", "content": content_blocks}],
        response_format={"type": "audio", "mime_type": mime_type},
        generation_config={"speech_config": speech_config},
    )

    latency_ms = round((time.perf_counter() - started) * 1000)

    output_audio = getattr(interaction, "output_audio", None)
    if output_audio is None or not getattr(output_audio, "data", None):
        errors = getattr(interaction, "errors", None)
        raise RuntimeError(
            f"Model '{model}' did not return audio output (status={getattr(interaction, 'status', 'unknown')}, errors={errors})."
        )

    raw_data = output_audio.data
    if isinstance(raw_data, bytes):
        audio_bytes = raw_data
        audio_b64 = base64.b64encode(raw_data).decode("ascii")
    else:
        audio_b64 = raw_data
        audio_bytes = base64.b64decode(raw_data)

    returned_mime = getattr(output_audio, "mime_type", None) or mime_type
    # Browser-friendly mime type normalization
    browser_mime = "audio/ogg" if returned_mime == "audio/ogg_opus" else returned_mime
    ext = AUDIO_EXTENSION_MAP.get(returned_mime, "wav")

    usage_info = _extract_usage(interaction, TTS_MODEL_RATES.get(model))

    return {
        "model": model,
        "status": getattr(interaction, "status", "completed"),
        "mime_type": browser_mime,
        "extension": ext,
        "audio_base64": audio_b64,
        "audio_bytes_len": len(audio_bytes),
        "sample_rate": getattr(output_audio, "sample_rate", None),
        "channels": getattr(output_audio, "channels", None),
        "latency_ms": latency_ms,
        "usage": usage_info,
    }


def _extract_word_annotations(interaction: Any) -> List[Dict[str, Any]]:
    """Extract word_info annotations (word timestamps & speaker labels) from Interaction steps."""
    words: List[Dict[str, Any]] = []
    steps = getattr(interaction, "steps", None) or []
    for step in steps:
        contents = getattr(step, "content", None) or []
        for item in contents:
            annotations = getattr(item, "annotations", None) or []
            for ann in annotations:
                if getattr(ann, "type", None) == "word_info":
                    words.append(
                        {
                            "text": getattr(ann, "text", "") or "",
                            "speaker": getattr(ann, "speaker", None),
                            "start_offset": getattr(ann, "start_offset", None),
                            "end_offset": getattr(ann, "end_offset", None),
                            "start_index": getattr(ann, "start_index", None),
                            "end_index": getattr(ann, "end_index", None),
                        }
                    )
    return words


def _group_speaker_segments(words: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Group consecutive word annotations by speaker label for readable diarized display."""
    if not words or not any(w.get("speaker") for w in words):
        return []

    segments: List[Dict[str, Any]] = []
    for w in words:
        speaker = w.get("speaker") or "Speaker"
        token_text = (w.get("text") or "").strip()
        if not token_text:
            continue
        if segments and segments[-1]["speaker"] == speaker:
            segments[-1]["text"] += " " + token_text
            if w.get("end_offset"):
                segments[-1]["end_offset"] = w["end_offset"]
        else:
            segments.append(
                {
                    "speaker": speaker,
                    "start_offset": w.get("start_offset"),
                    "end_offset": w.get("end_offset"),
                    "text": token_text,
                }
            )
    return segments


def _normalize_audio_mime(mime_type: Optional[str], filename: str = "") -> str:
    """Normalize browser/OS audio MIME types to values accepted by the Gemini API."""
    mt = (mime_type or "").split(";")[0].strip().lower()
    if mt == "audio/x-wav" or mt == "audio/wave":
        return "audio/wav"
    if mt == "audio/mp4" or mt == "audio/x-m4a":
        return "audio/m4a"
    if mt in {
        "audio/wav",
        "audio/mp3",
        "audio/mpeg",
        "audio/webm",
        "audio/ogg",
        "audio/flac",
        "audio/aac",
        "audio/m4a",
        "audio/opus",
        "audio/aiff",
        "audio/l16",
    }:
        return mt

    ext = os.path.splitext(filename.lower())[1]
    ext_map = {
        ".wav": "audio/wav",
        ".mp3": "audio/mp3",
        ".webm": "audio/webm",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".aac": "audio/aac",
        ".m4a": "audio/m4a",
        ".opus": "audio/opus",
    }
    return ext_map.get(ext, "audio/wav")


def transcribe_audio(
    *,
    audio_bytes: bytes,
    filename: str = "recording.wav",
    mime_type: Optional[str] = None,
    model: str = "gemini-3.5-transcribe",
    mode: str = "verbatim",
    diarization: bool = False,
    word_timestamps: bool = False,
    custom_vocabulary: Optional[List[str]] = None,
    language_hints: Optional[List[str]] = None,
    multimodal_prompt: str = "",
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Transcribe audio using dedicated gemini-3.5-transcribe or general multimodal Gemini."""
    if not audio_bytes:
        raise ValueError("Audio payload is empty.")

    client = create_client(api_key)
    norm_mime = _normalize_audio_mime(mime_type, filename)
    started = time.perf_counter()

    uploaded_file = None
    tmp_path = None
    try:
        # Use inline base64 for <= 13 MB, Files API for larger audio files
        if len(audio_bytes) <= INLINE_AUDIO_LIMIT_BYTES:
            audio_input: Dict[str, Any] = {
                "type": "audio",
                "data": base64.b64encode(audio_bytes).decode("ascii"),
                "mime_type": norm_mime,
            }
            upload_method = "inline_base64"
        else:
            suffix = os.path.splitext(filename)[1] or ".wav"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name
            uploaded_file = client.files.upload(file=tmp_path, config={"mime_type": norm_mime})
            audio_input = {
                "type": "audio",
                "uri": uploaded_file.uri,
                "mime_type": uploaded_file.mime_type or norm_mime,
            }
            upload_method = "files_api"

        warnings: List[str] = []

        if model == "gemini-3.5-transcribe":
            vocab = [t.strip() for t in (custom_vocabulary or []) if t.strip()]
            hints = [h.strip() for h in (language_hints or []) if h.strip()]

            # Enforce official API compatibility constraints gracefully
            eff_diarization = diarization
            eff_timestamps = word_timestamps
            if mode == "smart":
                if eff_diarization or eff_timestamps:
                    warnings.append(
                        "Smart transcription mode does not support speaker diarization or word timestamps; disabled automatically."
                    )
                eff_diarization = False
                eff_timestamps = False
                mode_cfg: Dict[str, Any] = {"type": "smart"}
            else:
                if vocab and (eff_diarization or eff_timestamps):
                    warnings.append(
                        "Custom vocabulary cannot be combined with speaker diarization or word timestamps in Gemini 3.5 Transcribe; diarization/timestamps were disabled for this request."
                    )
                    eff_diarization = False
                    eff_timestamps = False

                mode_cfg = {"type": "verbatim"}
                if eff_diarization:
                    mode_cfg["diarization_mode"] = "speaker"
                if eff_timestamps:
                    mode_cfg["timestamp_granularities"] = ["word"]

            transcription_cfg: Dict[str, Any] = {"mode": mode_cfg}
            if vocab:
                transcription_cfg["custom_vocabulary"] = vocab[:1000]
            if hints:
                transcription_cfg["language_codes"] = hints

            interaction = client.interactions.create(
                model=model,
                input=[audio_input],
                generation_config={"transcription_config": transcription_cfg},
            )
            latency_ms = round((time.perf_counter() - started) * 1000)
            transcript_text = getattr(interaction, "output_text", None) or ""
            words = _extract_word_annotations(interaction)
            segments = _group_speaker_segments(words)
            usage_info = _extract_usage(interaction, STT_MODEL_RATES.get(model))
            status_val = getattr(interaction, "status", "completed")
        else:
            # General multimodal audio understanding comparison mode (e.g., gemini-3.5-flash-lite)
            prompt = (multimodal_prompt or "").strip() or (
                "Transcribe this audio accurately in its original language(s) (preserving Hindi Devanagari, "
                "English, or Hinglish code-switching as spoken). Return only the clean transcript."
            )
            media_part = (
                uploaded_file
                if uploaded_file is not None
                else types.Part.from_bytes(data=audio_bytes, mime_type=norm_mime)
            )
            gen_resp = client.models.generate_content(
                model=model,
                contents=[prompt, media_part],
            )
            latency_ms = round((time.perf_counter() - started) * 1000)
            transcript_text = getattr(gen_resp, "text", None) or ""
            words = []
            segments = []
            um = getattr(gen_resp, "usage_metadata", None)
            in_tok = getattr(um, "prompt_token_count", None) or 0
            out_tok = getattr(um, "candidates_token_count", None) or 0
            tot_tok = getattr(um, "total_token_count", None) or (in_tok + out_tok)
            rates = STT_MODEL_RATES.get(model)
            est_cost = None
            if rates and (in_tok or out_tok):
                est_cost = round(
                    (in_tok / 1_000_000) * rates["input_rate_per_1m"]
                    + (out_tok / 1_000_000) * rates["output_rate_per_1m"],
                    6,
                )
            usage_info = {
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "total_tokens": tot_tok,
                "estimated_cost_usd": est_cost,
            }
            status_val = "completed"

        return {
            "model": model,
            "status": status_val,
            "transcript": transcript_text.strip(),
            "words": words,
            "segments": segments,
            "mime_type": norm_mime,
            "audio_bytes_len": len(audio_bytes),
            "upload_method": upload_method,
            "latency_ms": latency_ms,
            "usage": usage_info,
            "warnings": warnings,
        }
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        if uploaded_file is not None:
            try:
                client.files.delete(name=uploaded_file.name)
            except Exception:
                pass
