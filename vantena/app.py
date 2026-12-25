import json, re
from difflib import SequenceMatcher
from fastapi import FastAPI, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import sarvam_client as sarvam

app = FastAPI()
LESSONS = json.load(open("data/lessons.json", encoding="utf-8"))
PASS_THRESHOLD = 0.30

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
def lessons():
    return LESSONS

@app.post("/api/speak")
def speak(req: SpeakReq):
    return {"audio_b64": sarvam.speak(req.text, req.language_code, req.speaker)}

@app.post("/api/transliterate")
def transliterate(req: TranslitReq):
    return {"text": sarvam.transliterate(req.text, req.source, req.target)}

@app.post("/api/listen")
async def listen(file: UploadFile, target: str, mother_tongue: str = "Hindi"):
    heard = sarvam.listen(file.file)
    score = speech_match_score(heard, target)
    passed = score >= PASS_THRESHOLD
    feedback = sarvam.tutor_feedback(target, heard, mother_tongue, passed)
    return {"heard": heard, "score": score, "passed": passed, "feedback": feedback}

app.mount("/", StaticFiles(directory="static", html=True), name="static")
