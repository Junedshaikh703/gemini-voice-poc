"use strict";

const state = {
  config: null,
  ttsMode: "single",
  sttSource: "upload",
  lastTtsBlob: null,
  lastTtsFilename: "gemini-tts.wav",
  sttBlob: null,
  sttFilename: "",
  sttAudioUrl: null,
  // Mic recorder state
  mediaStream: null,
  audioCtx: null,
  processorNode: null,
  analyserNode: null,
  recordedSamples: [],
  recordingSampleRate: 16000,
  timerInterval: null,
  meterRaf: null,
  recordStartTime: 0,
};

const $ = (id) => document.getElementById(id);

function getSessionHeaders() {
  const key = $("session-api-key").value.trim();
  return key ? { "X-Gemini-Api-Key": key } : {};
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function parseOffsetSeconds(offset) {
  if (!offset) return null;
  if (typeof offset === "number") return offset;
  const match = String(offset).match(/([\d.]+)/);
  return match ? parseFloat(match[1]) : null;
}

function renderMetrics(container, items) {
  container.innerHTML = "";
  items.forEach(([label, value]) => {
    if (value === null || value === undefined || value === "") return;
    const div = document.createElement("div");
    div.className = "metric-pill";
    div.innerHTML = `${label}: <strong>${value}</strong>`;
    container.appendChild(div);
  });
}

function populateVoiceSelect(selectEl, voices, defaultVoice) {
  selectEl.innerHTML = "";
  voices.forEach((v) => {
    const opt = document.createElement("option");
    opt.value = v.name;
    opt.textContent = v.gender ? `${v.name} — ${v.gender} (${v.tone})` : `${v.display_name || v.name}`;
    if (v.name === defaultVoice) opt.selected = true;
    selectEl.appendChild(opt);
  });
}

// ==================== INITIALIZATION ====================

async function init() {
  const res = await fetch("/api/config");
  const cfg = await res.json();
  state.config = cfg;

  // API key status badge
  const statusEl = $("env-status");
  if (cfg.has_env_key) {
    statusEl.textContent = "GEMINI_API_KEY loaded from .env";
    statusEl.className = "status-pill status-ok";
  } else {
    statusEl.textContent = "No .env key — enter session key ->";
    statusEl.className = "status-pill status-warn";
  }

  // TTS Models
  cfg.tts_models.forEach((m) => {
    const opt = document.createElement("option");
    opt.value = m.id;
    opt.textContent = m.label;
    $("tts-model").appendChild(opt);
  });

  // STT Models
  cfg.stt_models.forEach((m) => {
    const opt = document.createElement("option");
    opt.value = m.id;
    opt.textContent = m.label;
    $("stt-model").appendChild(opt);
  });

  // Voices
  populateVoiceSelect($("tts-voice"), cfg.voices, "Sulafat");
  populateVoiceSelect($("sp1-voice"), cfg.voices, "Puck");
  populateVoiceSelect($("sp2-voice"), cfg.voices, "Aoede");

  // Styles & Pace
  cfg.style_presets.forEach((s) => {
    const opt = document.createElement("option");
    opt.value = s.id;
    opt.textContent = s.label;
    $("tts-style-preset").appendChild(opt);
  });

  cfg.pace_options.forEach((p) => {
    const opt = document.createElement("option");
    opt.value = p.id;
    opt.textContent = p.label;
    if (p.id === "normal") opt.selected = true;
    $("tts-pace").appendChild(opt);
  });

  // Vocal cues
  const cueBar = $("vocal-cue-bar");
  cfg.vocal_cues.forEach((cue) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "cue-btn";
    btn.textContent = cue.tag;
    btn.title = `Insert ${cue.label}`;
    btn.addEventListener("click", () => insertVocalCue(cue.tag));
    cueBar.appendChild(btn);
  });

  // Demo presets
  const presetBox = $("tts-presets");
  cfg.demo_presets.forEach((preset) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chip-btn";
    btn.textContent = preset.label;
    btn.addEventListener("click", () => applyDemoPreset(preset));
    presetBox.appendChild(btn);
  });

  // Apply first preset by default
  if (cfg.demo_presets.length > 0) {
    applyDemoPreset(cfg.demo_presets[0]);
  }

  bindEvents();
  updateSttConstraintUi();
}

function insertVocalCue(tag) {
  const ta = $("tts-text");
  const start = ta.selectionStart ?? ta.value.length;
  const end = ta.selectionEnd ?? ta.value.length;
  const before = ta.value.slice(0, start);
  const after = ta.value.slice(end);
  const sepBefore = before && !before.endsWith(" ") ? " " : "";
  const sepAfter = after && !after.startsWith(" ") ? " " : "";
  ta.value = `${before}${sepBefore}${tag}${sepAfter}${after}`;
  ta.focus();
  updateCharCount();
}

function updateCharCount() {
  $("tts-char-count").textContent = `${$("tts-text").value.length} chars`;
}

function setTtsMode(mode) {
  state.ttsMode = mode;
  document.querySelectorAll("[data-tts-mode]").forEach((b) => {
    b.classList.toggle("active", b.dataset.ttsMode === mode);
  });
  $("tts-single-controls").classList.toggle("hidden", mode !== "single");
  $("tts-multi-controls").classList.toggle("hidden", mode !== "multi");
  if (mode === "multi" && $("turns-container").children.length === 0) {
    addTurnRow($("sp1-name").value, "upbeat and friendly", "Hello! How are you doing today?");
    addTurnRow($("sp2-name").value, "warm and conversational", "I am doing great! <laugh> Excited to test Gemini 3.8 TTS.");
  }
}

function addTurnRow(speaker = "", style = "", text = "") {
  const sp1 = $("sp1-name").value.trim() || "Speaker 1";
  const sp2 = $("sp2-name").value.trim() || "Speaker 2";
  const card = document.createElement("div");
  card.className = "turn-card";
  card.innerHTML = `
    <div class="turn-top">
      <select class="turn-speaker">
        <option value="${sp1}" ${speaker === sp1 ? "selected" : ""}>${sp1}</option>
        <option value="${sp2}" ${speaker === sp2 ? "selected" : ""}>${sp2}</option>
      </select>
      <input type="text" class="turn-style" placeholder="Style (e.g. cheerful, calm)" value="${style.replace(/"/g, "&quot;")}" />
      <button type="button" class="btn-ghost btn-sm turn-remove">Remove</button>
    </div>
    <textarea class="turn-text" rows="2" placeholder="Dialogue line...">${text}</textarea>
  `;
  card.querySelector(".turn-remove").addEventListener("click", () => card.remove());
  $("turns-container").appendChild(card);
}

function syncTurnSpeakerOptions() {
  const sp1 = $("sp1-name").value.trim() || "Speaker 1";
  const sp2 = $("sp2-name").value.trim() || "Speaker 2";
  document.querySelectorAll(".turn-speaker").forEach((sel) => {
    const idx = sel.selectedIndex;
    sel.options[0].value = sp1;
    sel.options[0].textContent = sp1;
    sel.options[1].value = sp2;
    sel.options[1].textContent = sp2;
    sel.selectedIndex = idx;
  });
}

function applyDemoPreset(preset) {
  $("tts-language").value = preset.language || "";
  if (preset.mode === "multi") {
    setTtsMode("multi");
    $("sp1-name").value = preset.speaker1_name || "Aarav";
    $("sp1-voice").value = preset.speaker1_voice || "Puck";
    $("sp2-name").value = preset.speaker2_name || "Meera";
    $("sp2-voice").value = preset.speaker2_voice || "Aoede";
    $("turns-container").innerHTML = "";
    (preset.turns || []).forEach((t) => addTurnRow(t.speaker, t.style || "", t.text || ""));
  } else {
    setTtsMode("single");
    $("tts-voice").value = preset.voice || "Sulafat";
    $("tts-style-preset").value = preset.style || "natural";
    $("tts-pace").value = preset.pace || "normal";
    $("tts-custom-style").value = "";
    $("tts-text").value = preset.text || "";
    updateCharCount();
  }
}

// ==================== TTS REQUEST ====================

async function handleGenerateSpeech() {
  const btn = $("tts-generate-btn");
  const errEl = $("tts-error");
  const statusEl = $("tts-status");
  errEl.classList.add("hidden");

  const model = $("tts-model").value;
  const mime_type = $("tts-format").value;
  const language = $("tts-language").value;

  const payload = { model, mode: state.ttsMode, language, mime_type };

  if (state.ttsMode === "single") {
    const stylePresetObj = state.config.style_presets.find((s) => s.id === $("tts-style-preset").value);
    const paceObj = state.config.pace_options.find((p) => p.id === $("tts-pace").value);
    const customStyle = $("tts-custom-style").value.trim();

    payload.text = $("tts-text").value;
    payload.voice = $("tts-voice").value;
    payload.style = customStyle || (stylePresetObj ? stylePresetObj.style : "");
    payload.pace_modifier = paceObj ? paceObj.modifier : "";
  } else {
    const sp1 = $("sp1-name").value.trim();
    const sp2 = $("sp2-name").value.trim();
    payload.speakers = [
      { speaker: sp1, voice: $("sp1-voice").value },
      { speaker: sp2, voice: $("sp2-voice").value },
    ];
    payload.turns = Array.from(document.querySelectorAll(".turn-card")).map((card) => ({
      speaker: card.querySelector(".turn-speaker").value,
      style: card.querySelector(".turn-style").value.trim(),
      text: card.querySelector(".turn-text").value.trim(),
    }));
  }

  btn.disabled = true;
  statusEl.textContent = `Synthesizing with ${model}...`;

  try {
    const res = await fetch("/api/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...getSessionHeaders() },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "TTS request failed");

    const binaryStr = atob(data.audio_base64);
    const bytes = new Uint8Array(binaryStr.length);
    for (let i = 0; i < binaryStr.length; i++) bytes[i] = binaryStr.charCodeAt(i);
    const blob = new Blob([bytes], { type: data.mime_type });
    const url = URL.createObjectURL(blob);

    state.lastTtsBlob = blob;
    state.lastTtsFilename = `gemini-tts-${Date.now()}.${data.extension}`;

    const player = $("tts-audio-player");
    player.src = url;
    const dl = $("tts-download-btn");
    dl.href = url;
    dl.download = state.lastTtsFilename;

    const usage = data.usage || {};
    renderMetrics($("tts-metrics"), [
      ["Model", data.model],
      ["Latency", `${data.latency_ms} ms`],
      ["Size", formatBytes(data.audio_bytes_len)],
      ["Tokens (in/out)", `${usage.input_tokens || 0} / ${usage.output_tokens || 0}`],
      ["Est. Cost", usage.estimated_cost_usd != null ? `$${usage.estimated_cost_usd.toFixed(6)}` : "N/A"],
    ]);

    $("tts-result").classList.remove("hidden");
    statusEl.textContent = "Ready!";
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
    statusEl.textContent = "";
  } finally {
    btn.disabled = false;
  }
}

async function handleLoadExtendedVoices() {
  const btn = $("load-extended-voices");
  const errEl = $("tts-error");
  errEl.classList.add("hidden");
  btn.disabled = true;
  btn.textContent = "Loading...";
  try {
    const res = await fetch("/api/voices/extended", { headers: getSessionHeaders() });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Could not load extended voices");
    if (data.voices && data.voices.length > 0) {
      const merged = [
        ...state.config.voices,
        ...data.voices.filter((ev) => !state.config.voices.some((pv) => pv.name === ev.name)),
      ];
      const current = $("tts-voice").value;
      populateVoiceSelect($("tts-voice"), merged, current);
      btn.textContent = `Loaded +${data.voices.length} library voices`;
    } else {
      btn.textContent = "No custom voices found";
    }
  } catch (err) {
    errEl.textContent = `Extended Voices API: ${err.message}`;
    errEl.classList.remove("hidden");
    btn.textContent = "+ Load Extended Library";
  } finally {
    btn.disabled = false;
  }
}

// ==================== STT INPUT & RECORDER ====================

function setSttAudio(blob, filename) {
  if (state.sttAudioUrl) URL.revokeObjectURL(state.sttAudioUrl);
  state.sttBlob = blob;
  state.sttFilename = filename;
  state.sttAudioUrl = URL.createObjectURL(blob);

  $("stt-audio-player").src = state.sttAudioUrl;
  $("stt-audio-meta").textContent = `${filename} (${formatBytes(blob.size)})`;
  $("stt-audio-preview").classList.remove("hidden");
  $("stt-transcribe-btn").disabled = false;
}

function clearSttAudio() {
  if (state.sttAudioUrl) URL.revokeObjectURL(state.sttAudioUrl);
  state.sttBlob = null;
  state.sttFilename = "";
  state.sttAudioUrl = null;
  $("stt-file-input").value = "";
  $("stt-audio-player").removeAttribute("src");
  $("stt-audio-preview").classList.add("hidden");
  $("stt-transcribe-btn").disabled = true;
}

function updateSttConstraintUi() {
  const isDedicated = $("stt-model").value === "gemini-3.5-transcribe";
  $("stt-mode-wrap").classList.toggle("hidden", !isDedicated);
  $("stt-lang-wrap").classList.toggle("hidden", !isDedicated);
  $("stt-transcribe-options").classList.toggle("hidden", !isDedicated);
  $("stt-multimodal-options").classList.toggle("hidden", isDedicated);

  if (!isDedicated) return;

  const isSmart = $("stt-mode").value === "smart";
  const hasVocab = $("stt-vocab").value.trim().length > 0;
  const disableAnnotations = isSmart || hasVocab;

  $("stt-diarization").disabled = disableAnnotations;
  $("stt-timestamps").disabled = disableAnnotations;
  if (disableAnnotations) {
    $("stt-diarization").checked = false;
    $("stt-timestamps").checked = false;
  }

  const note = $("stt-constraint-note");
  if (isSmart) {
    note.textContent = "Note: Smart mode automatically removes filler words & formats punctuation, and cannot be combined with speaker diarization or word timestamps.";
    note.classList.remove("hidden");
  } else if (hasVocab) {
    note.textContent = "Note: Gemini 3.5 Transcribe cannot combine Custom Vocabulary with speaker diarization or word timestamps.";
    note.classList.remove("hidden");
  } else {
    note.classList.add("hidden");
  }
}

// Pure Web Audio API -> 16-bit 16kHz Mono WAV encoder
function encodeWav16k(float32Chunks, inputSampleRate) {
  let totalLen = 0;
  float32Chunks.forEach((c) => (totalLen += c.length));
  const merged = new Float32Array(totalLen);
  let offset = 0;
  float32Chunks.forEach((c) => {
    merged.set(c, offset);
    offset += c.length;
  });

  // Downsample to 16 kHz for clean, compact STT input
  const targetRate = 16000;
  let samples = merged;
  if (inputSampleRate > targetRate) {
    const ratio = inputSampleRate / targetRate;
    const newLen = Math.round(merged.length / ratio);
    samples = new Float32Array(newLen);
    for (let i = 0; i < newLen; i++) {
      samples[i] = merged[Math.min(Math.floor(i * ratio), merged.length - 1)];
    }
  }

  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const writeStr = (pos, str) => {
    for (let i = 0; i < str.length; i++) view.setUint8(pos + i, str.charCodeAt(i));
  };

  writeStr(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // Mono
  view.setUint32(24, targetRate, true);
  view.setUint32(28, targetRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, samples.length * 2, true);

  let idx = 44;
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(idx, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    idx += 2;
  }
  return new Blob([buffer], { type: "audio/wav" });
}

async function startMicRecording() {
  const errEl = $("stt-error");
  errEl.classList.add("hidden");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    const ctx = new AudioCtx();
    const source = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 256;

    const processor = ctx.createScriptProcessor(4096, 1, 1);
    state.recordedSamples = [];
    state.recordingSampleRate = ctx.sampleRate;

    processor.onaudioprocess = (e) => {
      const ch = e.inputBuffer.getChannelData(0);
      state.recordedSamples.push(new Float32Array(ch));
    };

    source.connect(analyser);
    analyser.connect(processor);
    processor.connect(ctx.destination);

    state.mediaStream = stream;
    state.audioCtx = ctx;
    state.processorNode = processor;
    state.analyserNode = analyser;
    state.recordStartTime = Date.now();

    $("mic-record-btn").disabled = true;
    $("mic-stop-btn").disabled = false;

    state.timerInterval = setInterval(() => {
      const sec = Math.floor((Date.now() - state.recordStartTime) / 1000);
      const mm = String(Math.floor(sec / 60)).padStart(2, "0");
      const ss = String(sec % 60).padStart(2, "0");
      $("mic-timer").textContent = `${mm}:${ss}`;
    }, 250);

    const freqData = new Uint8Array(analyser.frequencyBinCount);
    const updateMeter = () => {
      analyser.getByteFrequencyData(freqData);
      const avg = freqData.reduce((a, b) => a + b, 0) / freqData.length;
      $("mic-meter-fill").style.width = `${Math.min(100, Math.round((avg / 128) * 100))}%`;
      state.meterRaf = requestAnimationFrame(updateMeter);
    };
    updateMeter();
  } catch (err) {
    errEl.textContent = `Microphone access failed: ${err.message}. Check browser permissions (works on localhost/HTTPS).`;
    errEl.classList.remove("hidden");
  }
}

function stopMicRecording() {
  if (state.timerInterval) clearInterval(state.timerInterval);
  if (state.meterRaf) cancelAnimationFrame(state.meterRaf);
  $("mic-meter-fill").style.width = "0%";

  if (state.processorNode) state.processorNode.disconnect();
  if (state.audioCtx) state.audioCtx.close();
  if (state.mediaStream) state.mediaStream.getTracks().forEach((t) => t.stop());

  $("mic-record-btn").disabled = false;
  $("mic-stop-btn").disabled = true;

  if (state.recordedSamples.length > 0) {
    const wavBlob = encodeWav16k(state.recordedSamples, state.recordingSampleRate);
    setSttAudio(wavBlob, `mic-recording-${Date.now()}.wav`);
  }
}

// ==================== STT REQUEST ====================

async function handleTranscribe() {
  if (!state.sttBlob) return;

  const btn = $("stt-transcribe-btn");
  const errEl = $("stt-error");
  const warnEl = $("stt-warning");
  const statusEl = $("stt-status");
  errEl.classList.add("hidden");
  warnEl.classList.add("hidden");

  const model = $("stt-model").value;
  const form = new FormData();
  form.append("audio", state.sttBlob, state.sttFilename || "audio.wav");
  form.append("model", model);
  form.append("mode", $("stt-mode").value);
  form.append("diarization", String($("stt-diarization").checked));
  form.append("word_timestamps", String($("stt-timestamps").checked));
  form.append("custom_vocabulary", $("stt-vocab").value.trim());
  form.append("language_hints", $("stt-language-hints").value);
  form.append("multimodal_prompt", $("stt-prompt").value.trim());

  btn.disabled = true;
  statusEl.textContent = `Transcribing with ${model}...`;

  try {
    const res = await fetch("/api/stt", {
      method: "POST",
      headers: getSessionHeaders(),
      body: form,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Transcription failed");

    if (data.warnings && data.warnings.length > 0) {
      warnEl.textContent = data.warnings.join(" ");
      warnEl.classList.remove("hidden");
    }

    $("stt-transcript-text").textContent = data.transcript || "(No speech detected)";

    // Speaker segments
    const segWrap = $("stt-segments-wrap");
    const segList = $("stt-segments-list");
    segList.innerHTML = "";
    if (data.segments && data.segments.length > 0) {
      data.segments.forEach((seg) => {
        const div = document.createElement("div");
        div.className = "segment-item";
        const timeRange = seg.start_offset ? ` · ${seg.start_offset} → ${seg.end_offset || ""}` : "";
        div.innerHTML = `<div class="segment-meta">${seg.speaker}${timeRange}</div><div>${seg.text}</div>`;
        segList.appendChild(div);
      });
      segWrap.classList.remove("hidden");
    } else {
      segWrap.classList.add("hidden");
    }

    // Word timestamps
    const wordsWrap = $("stt-words-wrap");
    const wordsList = $("stt-words-list");
    wordsList.innerHTML = "";
    if (data.words && data.words.length > 0) {
      data.words.forEach((w) => {
        const btnWord = document.createElement("button");
        btnWord.type = "button";
        btnWord.className = "word-chip";
        const startSec = parseOffsetSeconds(w.start_offset);
        const tsLabel = startSec !== null ? `${startSec.toFixed(2)}s` : "";
        btnWord.innerHTML = `${w.text}<small>${tsLabel}</small>`;
        if (startSec !== null) {
          btnWord.addEventListener("click", () => {
            const player = $("stt-audio-player");
            player.currentTime = startSec;
            player.play();
          });
        }
        wordsList.appendChild(btnWord);
      });
      wordsWrap.classList.remove("hidden");
    } else {
      wordsWrap.classList.add("hidden");
    }

    const usage = data.usage || {};
    renderMetrics($("stt-metrics"), [
      ["Model", data.model],
      ["Latency", `${data.latency_ms} ms`],
      ["Input", `${data.mime_type} · ${formatBytes(data.audio_bytes_len)} (${data.upload_method})`],
      ["Tokens (in/out)", `${usage.input_tokens || 0} / ${usage.output_tokens || 0}`],
      ["Est. Cost", usage.estimated_cost_usd != null ? `$${usage.estimated_cost_usd.toFixed(6)}` : "N/A"],
    ]);

    $("stt-result").classList.remove("hidden");
    statusEl.textContent = "Complete!";
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
    statusEl.textContent = "";
  } finally {
    btn.disabled = !state.sttBlob;
  }
}

// ==================== EVENT BINDING ====================

function bindEvents() {
  $("toggle-key-vis").addEventListener("click", () => {
    const inp = $("session-api-key");
    const isPwd = inp.type === "password";
    inp.type = isPwd ? "text" : "password";
    $("toggle-key-vis").textContent = isPwd ? "Hide" : "Show";
  });

  document.querySelectorAll("[data-tts-mode]").forEach((btn) => {
    btn.addEventListener("click", () => setTtsMode(btn.dataset.ttsMode));
  });

  document.querySelectorAll("[data-stt-source]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.sttSource = btn.dataset.sttSource;
      document.querySelectorAll("[data-stt-source]").forEach((b) => {
        b.classList.toggle("active", b.dataset.sttSource === state.sttSource);
      });
      $("stt-upload-area").classList.toggle("hidden", state.sttSource !== "upload");
      $("stt-mic-area").classList.toggle("hidden", state.sttSource !== "mic");
    });
  });

  $("tts-text").addEventListener("input", updateCharCount);
  $("sp1-name").addEventListener("input", syncTurnSpeakerOptions);
  $("sp2-name").addEventListener("input", syncTurnSpeakerOptions);
  $("add-turn-btn").addEventListener("click", () => addTurnRow($("sp1-name").value, "", ""));
  $("tts-generate-btn").addEventListener("click", handleGenerateSpeech);
  $("load-extended-voices").addEventListener("click", handleLoadExtendedVoices);

  $("tts-to-stt-btn").addEventListener("click", () => {
    if (!state.lastTtsBlob) return;
    setSttAudio(state.lastTtsBlob, state.lastTtsFilename);
    $("stt-panel").scrollIntoView({ behavior: "smooth" });
  });

  // STT upload / drag-and-drop
  const dz = $("stt-upload-area");
  $("stt-browse-btn").addEventListener("click", () => $("stt-file-input").click());
  $("stt-file-input").addEventListener("change", (e) => {
    const f = e.target.files[0];
    if (f) setSttAudio(f, f.name);
  });
  dz.addEventListener("dragover", (e) => {
    e.preventDefault();
    dz.classList.add("dragover");
  });
  dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
  dz.addEventListener("drop", (e) => {
    e.preventDefault();
    dz.classList.remove("dragover");
    const f = e.dataTransfer.files[0];
    if (f) setSttAudio(f, f.name);
  });

  $("stt-clear-audio").addEventListener("click", clearSttAudio);
  $("mic-record-btn").addEventListener("click", startMicRecording);
  $("mic-stop-btn").addEventListener("click", stopMicRecording);
  $("stt-transcribe-btn").addEventListener("click", handleTranscribe);

  $("stt-model").addEventListener("change", updateSttConstraintUi);
  $("stt-mode").addEventListener("change", updateSttConstraintUi);
  $("stt-vocab").addEventListener("input", updateSttConstraintUi);

  $("stt-copy-btn").addEventListener("click", async () => {
    const txt = $("stt-transcript-text").textContent;
    await navigator.clipboard.writeText(txt);
    $("stt-copy-btn").textContent = "Copied!";
    setTimeout(() => ($("stt-copy-btn").textContent = "Copy Text"), 1500);
  });
}

document.addEventListener("DOMContentLoaded", init);
