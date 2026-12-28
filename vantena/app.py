import base64
import binascii
import json
import re
import unicodedata
from difflib import SequenceMatcher
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
import sarvam_client as sarvam
from pathlib import Path

app = FastAPI()
DATA_DIR = Path(__file__).parent / "data"
LESSONS_BY_TARGET = {}
for lesson_file in ("lessons.json", "lessons_hi_from_te.json"):
    with (DATA_DIR / lesson_file).open(encoding="utf-8") as source:
        lesson = json.load(source)
    LESSONS_BY_TARGET[lesson["target"]] = lesson
PASS_THRESHOLD = 0.30
LANGUAGE_NAMES = {
    "hi-IN": "Hindi",
    "te-IN": "Telugu",
    "ta-IN": "Tamil",
    "kn-IN": "Kannada",
    "bn-IN": "Bengali",
    "mr-IN": "Marathi",
    "gu-IN": "Gujarati",
    "ml-IN": "Malayalam",
    "od-IN": "Odia",
    "ur-IN": "Urdu",
}

SCENARIOS = {
    "sugarcane": {
        "title": "Sugarcane juice",
        "subtitle": "Order a fresh glass",
        "icon": "SC",
        "phrases": [
            "One glass of sugarcane juice, please.",
            "Please add less ice.",
            "How much does it cost?",
        ],
    },
    "coconut": {
        "title": "Coconut water",
        "subtitle": "Ask for a tender coconut",
        "icon": "CW",
        "phrases": [
            "One tender coconut, please.",
            "Please open it from the top.",
            "Can I have it without a straw?",
        ],
    },
    "vehicles": {
        "title": "Ride a vehicle",
        "subtitle": "Talk to a cab or auto driver",
        "icon": "RC",
        "phrases": [
            "Please take me to this address.",
            "How much is the fare?",
            "Please turn on the meter.",
        ],
    },
    "metro": {
        "title": "Take the metro",
        "subtitle": "Find a platform and buy a ticket",
        "icon": "M",
        "phrases": [
            "Where is the nearest metro station?",
            "One ticket, please.",
            "Which platform goes to this station?",
        ],
    },
    "hospital": {
        "title": "Nearby hospital",
        "subtitle": "Ask for urgent directions",
        "icon": "H",
        "phrases": [
            "Where is the nearest hospital?",
            "I need a doctor.",
            "Please call for help.",
        ],
    },
    "school": {
        "title": "Nearby school",
        "subtitle": "Find a school or ask for directions",
        "icon": "S",
        "phrases": [
            "Where is the nearest school?",
            "How do I get there?",
            "Is this the main road?",
        ],
    },
}

class SpeakReq(BaseModel):
    text: str
    language_code: str
    speaker: str

class TranslitReq(BaseModel):
    text: str
    source: str
    target: str

class TryPhraseReq(BaseModel):
    text: str
    mother_tongue: str
    target: str
    input_script: Literal["native", "romanized"] = "native"

class ScriptCheckReq(BaseModel):
    image_data: str = Field(max_length=1_500_000)
    language_code: Literal["hi-IN", "te-IN"]
    expected_character: str = Field(min_length=1, max_length=4)

SPEAKERS_BY_TARGET = {
    "te-IN": "tarun_te_narration",
    "hi-IN": "simran_hi_social_energetic",
    "ta-IN": "anushka",
    "kn-IN": "anushka",
    "bn-IN": "anushka",
    "mr-IN": "anushka",
    "gu-IN": "anushka",
    "ml-IN": "anushka",
    "od-IN": "anushka",
    "ur-IN": "anushka",
}

def sarvam_call(operation, *args):
    try:
        return operation(*args)
    except sarvam.SarvamConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

def speech_match_score(heard, target):
    normalize = lambda text: re.sub(r"[^a-z]", "", text.lower())
    heard_normalized = normalize(heard)
    target_normalized = normalize(target)
    if not heard_normalized or not target_normalized:
        return 0.0
    return SequenceMatcher(
        None, heard_normalized, target_normalized, autojunk=False
    ).ratio()

@app.get("/api/health")
def health():
    configured = sarvam.client is not None
    return {
        "status": "ok" if configured else "degraded",
        "sarvam_configured": configured,
    }

@app.get("/api/lessons")
def lessons(target: str = "te-IN"):
    if target not in LESSONS_BY_TARGET:
        raise HTTPException(status_code=404, detail="Lesson pair not found")
    return LESSONS_BY_TARGET[target]

@app.get("/api/languages")
def languages():
    return [
        {"code": code, "name": name}
        for code, name in LANGUAGE_NAMES.items()
    ]

@app.get("/api/scenarios")
def scenarios(mother_tongue: str = "hi-IN", target: str = "te-IN"):
    if mother_tongue not in LANGUAGE_NAMES or target not in LANGUAGE_NAMES:
        raise HTTPException(status_code=400, detail="Unsupported language pair")
    if mother_tongue == target:
        raise HTTPException(status_code=400, detail="Choose two different languages")

    return [
        {
            "id": scenario_id,
            "title": scenario["title"],
            "subtitle": scenario["subtitle"],
            "icon": scenario["icon"],
            "locked": False,
        }
        for scenario_id, scenario in SCENARIOS.items()
    ]

@app.get("/api/scenario")
def scenario(
    scenario_id: str,
    mother_tongue: str = "hi-IN",
    target: str = "te-IN",
):
    if scenario_id not in SCENARIOS:
        raise HTTPException(status_code=404, detail="Scenario not found")
    if mother_tongue not in LANGUAGE_NAMES or target not in LANGUAGE_NAMES:
        raise HTTPException(status_code=400, detail="Unsupported language pair")
    if mother_tongue == target:
        raise HTTPException(status_code=400, detail="Choose two different languages")

    scenario_data = SCENARIOS[scenario_id]
    nodes = []
    for index, phrase in enumerate(scenario_data["phrases"], start=1):
        translated = sarvam_call(
            sarvam.translate, phrase, "en-IN", target
        )
        meaning = sarvam_call(
            sarvam.translate, phrase, "en-IN", mother_tongue
        )
        pronunciation = sarvam_call(
            sarvam.transliterate, translated, target, "en-IN"
        )
        pronunciation_hint = sarvam_call(
            sarvam.transliterate, translated, target, mother_tongue
        )
        nodes.append({
            "id": f"{scenario_id}-{index}",
            "target_text": translated,
            "meaning": meaning,
            "sound_focus": pronunciation,
            "pronunciation_hint": pronunciation_hint,
            "exercise": "speak",
        })

    return {
        "id": scenario_id,
        "title": scenario_data["title"],
        "subtitle": scenario_data["subtitle"],
        "mother_tongue": mother_tongue,
        "mother_tongue_name": LANGUAGE_NAMES[mother_tongue],
        "target": target,
        "target_name": LANGUAGE_NAMES[target],
        "nodes": nodes,
    }

@app.post("/api/speak")
def speak(req: SpeakReq):
    return {"audio_b64": sarvam_call(sarvam.speak, req.text, req.language_code, req.speaker)}

@app.post("/api/transliterate")
def transliterate(req: TranslitReq):
    return {"text": sarvam_call(sarvam.transliterate, req.text, req.source, req.target)}

@app.post("/api/try-phrase")
def try_phrase(req: TryPhraseReq):
    if (
        req.mother_tongue not in LANGUAGE_NAMES
        or req.target not in LANGUAGE_NAMES
        or req.mother_tongue == req.target
    ):
        raise HTTPException(status_code=400, detail="Unsupported language pair")
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Enter a phrase to translate")

    source_text = req.text.strip()
    if req.input_script == "romanized":
        source_text = sarvam_call(
            sarvam.transliterate, source_text, "en-IN", req.mother_tongue
        )
    translated = sarvam_call(
        sarvam.translate, source_text, req.mother_tongue, req.target
    )
    sound_focus = sarvam_call(sarvam.transliterate, translated, req.target, "en-IN")
    audio = sarvam_call(
        sarvam.speak, translated, req.target, SPEAKERS_BY_TARGET[req.target]
    )
    return {
        "target_text": translated,
        "sound_focus": sound_focus,
        "audio_b64": audio,
    }

@app.post("/api/script-practice/check")
def check_script_practice(req: ScriptCheckReq):
    expected_range = (
        range(0x0900, 0x0980)
        if req.language_code == "hi-IN"
        else range(0x0C00, 0x0C80)
    )
    if not all(ord(character) in expected_range for character in req.expected_character):
        raise HTTPException(
            status_code=400, detail="Character does not match the selected script"
        )

    prefix = "data:image/png;base64,"
    if not req.image_data.startswith(prefix):
        raise HTTPException(status_code=400, detail="Upload a PNG writing sample")
    try:
        image_bytes = base64.b64decode(req.image_data[len(prefix):], validate=True)
    except (binascii.Error, ValueError) as error:
        raise HTTPException(status_code=400, detail="Invalid PNG image data") from error
    if len(image_bytes) > 1_000_000 or not image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(status_code=400, detail="Invalid or oversized PNG image")

    try:
        recognized = sarvam_call(
            sarvam.read_handwriting, image_bytes, req.language_code
        )
    except sarvam.SarvamDocumentAIError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    def normalize_indic_text(text):
        return "".join(
            character
            for character in unicodedata.normalize("NFC", text)
            if unicodedata.category(character)[0] in {"L", "M"}
        )

    correct = normalize_indic_text(recognized) == normalize_indic_text(
        req.expected_character
    )
    return {
        "recognized_text": recognized,
        "correct": correct,
    }

@app.post("/api/listen")
async def listen(
    file: UploadFile,
    target: str,
    target_language: str = "te-IN",
    mother_tongue: str = "hi-IN",
):
    if target_language not in LANGUAGE_NAMES or mother_tongue not in LANGUAGE_NAMES:
        raise HTTPException(status_code=400, detail="Unsupported language pair")

    heard = sarvam_call(sarvam.listen, file.file, target_language)
    score = speech_match_score(heard, target)
    passed = score >= PASS_THRESHOLD
    feedback = sarvam_call(
        sarvam.tutor_feedback, target, heard, LANGUAGE_NAMES[mother_tongue], passed
    )
    return {
        "heard": heard,
        "score": score,
        "passed": passed,
        "feedback": feedback,
    }

app.mount("/", StaticFiles(directory=str(Path(__file__).parent / "static"), html=True), name="static")
