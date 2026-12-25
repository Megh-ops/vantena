import json, re
from difflib import SequenceMatcher
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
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

def speech_match_score(heard, target):
    normalize = lambda text: re.sub(r"[^a-z]", "", text.lower())
    heard_normalized = normalize(heard)
    target_normalized = normalize(target)
    if not heard_normalized or not target_normalized:
        return 0.0
    return SequenceMatcher(
        None, heard_normalized, target_normalized, autojunk=False
    ).ratio()

@app.get("/api/lessons")
def lessons(target: str = "te-IN"):
    if target not in LESSONS_BY_TARGET:
        raise HTTPException(status_code=404, detail="Lesson pair not found")
    return LESSONS_BY_TARGET[target]

@app.post("/api/speak")
def speak(req: SpeakReq):
    return {"audio_b64": sarvam.speak(req.text, req.language_code, req.speaker)}

@app.post("/api/transliterate")
def transliterate(req: TranslitReq):
    return {"text": sarvam.transliterate(req.text, req.source, req.target)}

@app.post("/api/listen")
async def listen(
    file: UploadFile,
    target: str,
    target_language: str = "te-IN",
    mother_tongue: str = "hi-IN",
):
    if target_language not in LANGUAGE_NAMES or mother_tongue not in LANGUAGE_NAMES:
        raise HTTPException(status_code=400, detail="Unsupported language pair")

    heard = sarvam.listen(file.file, target_language)
    score = speech_match_score(heard, target)
    passed = score >= PASS_THRESHOLD
    feedback = sarvam.tutor_feedback(
        target, heard, LANGUAGE_NAMES[mother_tongue], passed
    )
    return {
        "heard": heard,
        "score": score,
        "passed": passed,
        "feedback": feedback,
    }

app.mount("/", StaticFiles(directory=str(Path(__file__).parent / "static"), html=True), name="static")
