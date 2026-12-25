import json, re
from fastapi import FastAPI, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import sarvam_client as sarvam

app = FastAPI()
LESSONS = json.load(open("data/lessons.json", encoding="utf-8"))

class SpeakReq(BaseModel):
    text: str
    language_code: str

class TranslitReq(BaseModel):
    text: str
    source: str
    target: str

@app.get("/api/lessons")
def lessons():
    return LESSONS

@app.post("/api/speak")
def speak(req: SpeakReq):
    return {"audio_b64": sarvam.speak(req.text, req.language_code)}

@app.post("/api/transliterate")
def transliterate(req: TranslitReq):
    return {"text": sarvam.transliterate(req.text, req.source, req.target)}

@app.post("/api/listen")
async def listen(file: UploadFile, target: str, mother_tongue: str = "Hindi"):
    heard = sarvam.listen(file.file)
    norm = lambda s: re.sub(r"[^a-z]", "", s.lower())
    score = 1.0 if norm(heard) == norm(target) else 0.0  # TODO: sound-level diff
    feedback = None if score == 1.0 else sarvam.tutor_feedback(target, heard, mother_tongue)
    return {"heard": heard, "score": score, "feedback": feedback}

app.mount("/", StaticFiles(directory="static", html=True), name="static")
