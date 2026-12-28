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
LANGUAGE_NAMES = {"hi-IN": "Hindi", "te-IN": "Telugu"}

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
