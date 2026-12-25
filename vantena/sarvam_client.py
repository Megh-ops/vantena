# All Sarvam calls live here. Model IDs verified against docs.sarvam.ai, 25 Dec 2026.
import os
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

def speak(text, language_code, speaker):
    """Bulbul v4 Flash TTS -> base64 audio string."""
    resp = client.text_to_speech.convert(
        text=text,
        language_code=language_code,
        model="bulbul:v4-flash",
        speaker=speaker,
        temperature=0.8,
        pace=0.95,
    )
    return resp.audios[0]

def listen(audio_file, language_code="unknown"):
    """Saaras STT in translit mode -> romanised transcript we can diff."""
    resp = client.speech_to_text.transcribe(
        file=audio_file, model="saaras:v4",
        language_code=language_code, mode="translit")
    return resp.transcript

def transliterate(text, source, target):
    """Write target-language text in the learner's mother-tongue script."""
    if source == target:
        return text

    if source != "en-IN" and target != "en-IN":
        romanized = client.text.transliterate(
            input=text,
            source_language_code=source,
            target_language_code="en-IN",
        ).transliterated_text
        text = romanized
        source = "en-IN"

    resp = client.text.transliterate(
        input=text, source_language_code=source, target_language_code=target)
    return resp.transliterated_text

def translate(text, source, target):
    """Mayura, colloquial register - how people actually talk."""
    resp = client.text.translate(
        input=text, source_language_code=source, target_language_code=target,
        model="mayura:v1", mode="modern-colloquial")
    return resp.translated_text

def tutor_feedback(target, heard, mother_tongue_name, passed):
    """105B Conversations gives a brief pronunciation cue in the learner's language."""
    resp = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[
            {"role": "system", "content":
             f"You are a lively, kind language coach. Reply in {mother_tongue_name} "
             "with one short, natural sentence. Start directly with a playful, "
             "phrase-specific reaction or wordplay; never open with generic praise "
             "like 'Nice work', 'Great effort', or 'your effort is great'. Keep it "
             "fun but never tease or embarrass the learner. Then give "
             "one clear, gentle pronunciation cue based on the target. If the learner "
             "did well, celebrate with a fresh playful line and model the target "
             "pronunciation. If they need another try, suggest one specific sound "
             "adjustment. Avoid 'say it more clearly'. If the transcript is uncertain, "
             "say so kindly rather than guessing. Vary your opening; do not reuse a "
             "stock catchphrase."},
            {"role": "user", "content":
             f"Learner tried to say: {target}. We heard: {heard}. "
             f"The attempt {'meets' if passed else 'does not meet'} the practice threshold. "
             "Give one supportive pronunciation cue in the requested language."}])
    return resp.choices[0].message.content
