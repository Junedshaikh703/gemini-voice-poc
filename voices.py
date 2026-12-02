"""Official Gemini TTS prebuilt studio voices and demo presets."""

PREBUILT_VOICES = [
    {"name": "Zephyr", "gender": "Female", "tone": "Bright"},
    {"name": "Puck", "gender": "Male", "tone": "Upbeat"},
    {"name": "Charon", "gender": "Male", "tone": "Informative"},
    {"name": "Kore", "gender": "Female", "tone": "Firm"},
    {"name": "Fenrir", "gender": "Male", "tone": "Excitable"},
    {"name": "Leda", "gender": "Female", "tone": "Youthful"},
    {"name": "Orus", "gender": "Male", "tone": "Firm"},
    {"name": "Aoede", "gender": "Female", "tone": "Breezy"},
    {"name": "Callirrhoe", "gender": "Female", "tone": "Easy-going"},
    {"name": "Autonoe", "gender": "Female", "tone": "Bright"},
    {"name": "Enceladus", "gender": "Male", "tone": "Breathy"},
    {"name": "Iapetus", "gender": "Male", "tone": "Clear"},
    {"name": "Umbriel", "gender": "Male", "tone": "Easy-going"},
    {"name": "Algieba", "gender": "Male", "tone": "Smooth"},
    {"name": "Despina", "gender": "Female", "tone": "Smooth"},
    {"name": "Erinome", "gender": "Female", "tone": "Clear"},
    {"name": "Algenib", "gender": "Male", "tone": "Gravelly"},
    {"name": "Rasalgethi", "gender": "Male", "tone": "Informative"},
    {"name": "Laomedeia", "gender": "Female", "tone": "Upbeat"},
    {"name": "Achernar", "gender": "Female", "tone": "Soft"},
    {"name": "Alnilam", "gender": "Male", "tone": "Firm"},
    {"name": "Schedar", "gender": "Male", "tone": "Even"},
    {"name": "Gacrux", "gender": "Female", "tone": "Mature"},
    {"name": "Pulcherrima", "gender": "Female", "tone": "Forward"},
    {"name": "Achird", "gender": "Male", "tone": "Friendly"},
    {"name": "Zubenelgenubi", "gender": "Male", "tone": "Casual"},
    {"name": "Vindemiatrix", "gender": "Female", "tone": "Gentle"},
    {"name": "Sadachbia", "gender": "Male", "tone": "Lively"},
    {"name": "Sadaltager", "gender": "Male", "tone": "Knowledgeable"},
    {"name": "Sulafat", "gender": "Female", "tone": "Warm"},
]

TTS_MODELS = [
    {
        "id": "gemini-3.8-flash-tts",
        "label": "Gemini 3.8 Flash TTS (Flagship Expressive)",
        "description": "Best acoustic fidelity, rich acting nuance, 132 languages, multi-speaker stability.",
        "input_rate_per_1m": 0.50,
        "output_rate_per_1m": 9.00,
    },
    {
        "id": "gemini-3.8-flash-lite-tts",
        "label": "Gemini 3.8 Flash-Lite TTS (Fast & Cost-Efficient)",
        "description": "High throughput and lower cost for voice agents, dubbing, and bulk narration.",
        "input_rate_per_1m": 0.50,
        "output_rate_per_1m": 6.00,
    },
]

STT_MODELS = [
    {
        "id": "gemini-3.5-transcribe",
        "label": "Gemini 3.5 Transcribe (Dedicated STT)",
        "description": "Dedicated ASR model with 85+ languages, Hindi/Hinglish code-switching, diarization, timestamps & smart mode.",
        "input_rate_per_1m": 2.00,
        "output_rate_per_1m": 12.00,
    },
    {
        "id": "gemini-3.5-flash-lite",
        "label": "Gemini 3.5 Flash-Lite (General Multimodal Audio)",
        "description": "Fast general multimodal model for transcription plus custom prompts, translation, or summaries.",
        "input_rate_per_1m": 0.25,
        "output_rate_per_1m": 1.50,
    },
]

STYLE_PRESETS = [
    {"id": "natural", "label": "Natural & Conversational", "style": "natural, clear, and conversational"},
    {"id": "cheerful", "label": "Cheerful & Friendly", "style": "cheerful, warm, and friendly"},
    {"id": "news", "label": "Professional News Anchor", "style": "crisp, authoritative broadcast news anchor"},
    {"id": "calm", "label": "Calm & Soothing Narration", "style": "calm, soothing, and gentle storytelling"},
    {"id": "excited", "label": "Excited & Energetic", "style": "excited, enthusiastic, and energetic"},
    {"id": "empathetic", "label": "Empathetic Support Agent", "style": "empathetic, patient, and reassuring customer support tone"},
    {"id": "whisper", "label": "Whispering & Secretive", "style": "softly whispering and secretive"},
    {"id": "dramatic", "label": "Dramatic & Expressive", "style": "dramatic, theatrical, and emotionally expressive"},
]

PACE_OPTIONS = [
    {"id": "very_slow", "label": "Very Slow (0.75x feel)", "modifier": "spoken very slowly and deliberately with clear pauses"},
    {"id": "slow", "label": "Slow & Clear", "modifier": "spoken slowly and clearly"},
    {"id": "normal", "label": "Normal Pace", "modifier": "at a natural, comfortable speaking pace"},
    {"id": "brisk", "label": "Brisk & Upbeat", "modifier": "at a brisk, lively speaking pace"},
    {"id": "fast", "label": "Fast & Energetic", "modifier": "spoken quickly and energetically"},
]

VOCAL_CUES = [
    {"tag": "<laugh>", "label": "Laugh"},
    {"tag": "<sigh>", "label": "Sigh"},
    {"tag": "<short pause>", "label": "Short Pause"},
    {"tag": "<breath>", "label": "Breath"},
    {"tag": "<cough>", "label": "Cough"},
]

DEMO_PRESETS = [
    {
        "id": "en_welcome",
        "label": "English — Expressive Welcome",
        "mode": "single",
        "language": "en-US",
        "voice": "Sulafat",
        "style": "cheerful",
        "pace": "normal",
        "text": "Welcome to the Gemini Voice Proof of Concept! <short pause> Notice how naturally the phrasing flows, with subtle warmth and realistic breathing. <laugh> Pretty impressive for synthetic speech, right?",
    },
    {
        "id": "hi_news",
        "label": "Hindi — Clear Narration",
        "mode": "single",
        "language": "hi-IN",
        "voice": "Kore",
        "style": "natural",
        "pace": "normal",
        "text": "नमस्ते! आज हम गूगल के नए जेमिनी टेक्स्ट-टू-स्पीच मॉडल का परीक्षण कर रहे हैं। <short pause> इसकी आवाज़ बहुत ही स्वाभाविक, स्पष्ट और भावपूर्ण है।",
    },
    {
        "id": "hinglish_casual",
        "label": "Hinglish — Mixed Hindi & English",
        "mode": "single",
        "language": "",
        "voice": "Puck",
        "style": "cheerful",
        "pace": "brisk",
        "text": "Hey guys, आज की meeting का agenda बहुत simple है। <short pause> पहले हम Gemini 3.8 TTS की voice quality check करेंगे, और फिर Hindi-English code-switching test करेंगे!",
    },
    {
        "id": "en_indian_accent",
        "label": "Indian English — Support Call",
        "mode": "single",
        "language": "en-IN",
        "voice": "Achird",
        "style": "empathetic",
        "pace": "normal",
        "text": "Good morning! Thank you for calling support. I completely understand how frustrating a delayed delivery can be. <short pause> Let me check your order status right away and get this sorted for you.",
    },
    {
        "id": "multi_hinglish",
        "label": "Multi-Speaker — Hindi/English Podcast",
        "mode": "multi",
        "language": "",
        "speaker1_name": "Aarav",
        "speaker1_voice": "Puck",
        "speaker2_name": "Meera",
        "speaker2_voice": "Aoede",
        "turns": [
            {
                "speaker": "Aarav",
                "style": "upbeat and curious podcast host",
                "text": "Welcome back everyone! Meera, तुमने नया Gemini 3.8 TTS try किया क्या?",
            },
            {
                "speaker": "Meera",
                "style": "excited and conversational",
                "text": "हाँ Aarav, अभी test किया! <laugh> Seriously, multi-speaker dialogue और Hindi pronunciation इतनी natural लग रही है कि फर्क बताना मुश्किल है।",
            },
        ],
    },
]
