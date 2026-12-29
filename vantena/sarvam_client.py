# All Sarvam calls live here. Model IDs verified against docs.sarvam.ai, 25 Dec 2026.
import os
import time
from io import BytesIO
from dotenv import load_dotenv
from sarvamai import SarvamAI

DOCUMENT_AI_TERMINAL_STATUSES = {
    "completed",
    "partially_completed",
    "failed",
    "rejected",
}

load_dotenv()
api_key = os.environ.get("SARVAM_API_KEY")
client = SarvamAI(api_subscription_key=api_key) if api_key else None


class SarvamConfigurationError(RuntimeError):
    pass


class SarvamDocumentAIError(RuntimeError):
    pass


def _client():
    if client is None:
        raise SarvamConfigurationError(
            "Sarvam features require SARVAM_API_KEY. Add it to vantena/.env."
        )
    return client

def speak(text, language_code, speaker, pace=0.95):
    """Bulbul v4 Flash TTS -> base64 audio string."""
    resp = _client().text_to_speech.convert(
        text=text,
        language_code=language_code,
        model="bulbul:v4-flash",
        speaker=speaker,
        temperature=0.8,
        pace=pace,
    )
    return resp.audios[0]

def listen(audio_file, language_code="unknown", mode="translit"):
    """Saaras STT: "translit" gives romanised text, "transcribe" native script."""
    resp = _client().speech_to_text.transcribe(
        file=audio_file, model="saaras:v4",
        language_code=language_code, mode=mode)
    return resp.transcript

def transliterate(text, source, target):
    """Write target-language text in the learner's mother-tongue script."""
    if source == target:
        return text

    sarvam_client = _client()
    if source != "en-IN" and target != "en-IN":
        romanized = sarvam_client.text.transliterate(
            input=text,
            source_language_code=source,
            target_language_code="en-IN",
        ).transliterated_text
        text = romanized
        source = "en-IN"

    resp = sarvam_client.text.transliterate(
        input=text, source_language_code=source, target_language_code=target)
    return resp.transliterated_text

def translate(
    text,
    source,
    target,
    mode="modern-colloquial",
    output_script="fully-native",
):
    """Mayura, colloquial register - how people actually talk."""
    resp = _client().text.translate(
        input=text, source_language_code=source, target_language_code=target,
        model="mayura:v1", mode=mode, output_script=output_script)
    return resp.translated_text


def read_handwriting(image_bytes, language_code):
    """Read one handwritten glyph from a PNG with Sarvam Vision Document AI."""
    sarvam_client = _client()
    job = sarvam_client.doc_ai.parse(
        file=[("writing.png", BytesIO(image_bytes), "image/png")],
        language=language_code,
        content_type="handwritten",
        output_format="md",
    )

    for _ in range(30):
        status = sarvam_client.doc_ai.get_status(job_id=job.job_id)
        if status.status in DOCUMENT_AI_TERMINAL_STATUSES:
            break
        time.sleep(1)
    else:
        raise SarvamDocumentAIError(
            "Handwriting recognition took too long. Please try again."
        )

    if status.status not in {"completed", "partially_completed"}:
        raise SarvamDocumentAIError(
            f"Handwriting recognition did not complete ({status.status})."
        )

    result = sarvam_client.doc_ai.get_results(job_id=job.job_id)
    return "\n".join(
        block.text
        for document in result.documents
        for page in (document.pages or [])
        for block in (page.blocks or [])
        if block.text
    ).strip()


def tutor_feedback(target, heard, mother_tongue_name, passed, match_percentage):
    """105B Conversations gives a transcript-aware cue in the learner's language."""
    resp = _client().chat.completions(
        model="sarvam-105b-conversations",
        messages=[
            {"role": "system", "content":
             f"You are a lively, kind language coach. Reply in {mother_tongue_name} "
             "in two short, natural sentences. First, name one specific thing that "
             "went right, grounded in the transcript (such as a correctly heard word "
             "or sound); do not give generic praise. Then offer one gentle, concrete "
             "pronunciation improvement based on the target. Keep the tone playful "
             "but never tease or embarrass the learner. Do not claim speech details "
             "that cannot be inferred from a transcript, and do not invent what the "
             "learner's mouth did. If the transcript is uncertain, say so kindly and "
             "give a modest next step. Avoid 'say it more clearly' and vary your "
             "wording. The provided match percentage compares text transcripts "
             "only; it is not acoustic pronunciation accuracy. Do not invent or "
             "change the percentage."},
            {"role": "user", "content":
             f"Learner tried to say: {target}. We heard: {heard}. "
             f"The transcript text-match score is {match_percentage:g}%. "
             f"The attempt {'meets' if passed else 'does not meet'} the practice threshold. "
             "Say what went right and give one useful next sound to practice."}])
    return resp.choices[0].message.content
