# All Sarvam calls live here. Model IDs verified against docs.sarvam.ai, 25 Dec 2026.
import os
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

def speak(text, language_code):
    """Bulbul TTS -> base64 audio string."""
    resp = client.text_to_speech.convert(
        text=text, language_code=language_code, model="bulbul:v4-flash")
    return resp.audios[0]

def listen(audio_file, language_code="unknown"):
    """Saaras STT in translit mode -> romanised transcript we can diff."""
    resp = client.speech_to_text.transcribe(
        file=audio_file, model="saaras:v4",
        language_code=language_code, mode="translit")
    return resp.transcript

def transliterate(text, source, target):
    """Write target-language text in the learner's mother-tongue script."""
    resp = client.text.transliterate(
        input=text, source_language_code=source, target_language_code=target)
    return resp.transliterated_text

def translate(text, source, target):
    """Mayura, colloquial register - how people actually talk."""
    resp = client.text.translate(
        input=text, source_language_code=source, target_language_code=target,
        model="mayura:v1", mode="modern-colloquial")
    return resp.translated_text

def tutor_feedback(target, heard, mother_tongue_name):
    """105B Conversations explains the miss in the mother tongue. One line."""
    resp = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[
            {"role": "system", "content":
             f"You are a friendly language tutor. Reply in {mother_tongue_name}, "
             "one short line, encouraging, specific about the sound that went wrong."},
            {"role": "user", "content":
             f"Learner tried to say: {target}. We heard: {heard}. "
             "What should they fix?"}])
    return resp.choices[0].message.content
