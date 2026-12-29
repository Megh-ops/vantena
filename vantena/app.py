import base64
import binascii
import json
import logging
import re
import unicodedata
from difflib import SequenceMatcher
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
import sarvam_client as sarvam
from pathlib import Path

logger = logging.getLogger(__name__)
app = FastAPI()
DATA_DIR = Path(__file__).parent / "data"
with (DATA_DIR / "lessons.json").open(encoding="utf-8") as source:
    LESSON_DATA = json.load(source)


def apply_lesson_corrections(data, corrections):
    """Override machine-drafted phrases, romanizations and pronunciation hints."""
    for unit in data["units"]:
        for concept in unit["concepts"]:
            for language, fix in corrections.get(concept["id"], {}).items():
                entry = concept["languages"][language]
                if "text" in fix:
                    entry["text"] = fix["text"]
                if "romanization" in fix:
                    entry["romanization"] = fix["romanization"]
                entry.setdefault("pronunciation_hints", {}).update(
                    fix.get("pronunciation_hints", {})
                )


# Kept separate so rerunning generate_languages.py cannot overwrite the fixes.
with (DATA_DIR / "lesson_corrections.json").open(encoding="utf-8") as source:
    apply_lesson_corrections(LESSON_DATA, json.load(source))

# Illustrative stops between Delhi and each flight destination. They replace the
# generator's "Checkpoint N" names; map positions stay schematic.
FLIGHT_STOPS = {
    "ta-IN": ["Gwalior", "Bhopal", "Nagpur", "Vijayawada"],
    "kn-IN": ["Kota", "Indore", "Pune", "Hubballi"],
    "ml-IN": ["Jaipur", "Ahmedabad", "Mumbai", "Mangaluru"],
    "bn-IN": ["Agra", "Lucknow", "Varanasi", "Patna"],
}
for code, cities in FLIGHT_STOPS.items():
    for pair, ordered in ((f"hi-IN:{code}", cities), (f"{code}:hi-IN", cities[::-1])):
        for hub, city in zip(LESSON_DATA["journeys"][pair]["hubs"][1:-1], ordered):
            hub["city"] = city
with (DATA_DIR / "call_ammamma.json").open(encoding="utf-8") as source:
    CALL_DATA = json.load(source)
# Every route ends with a phone call to the grandmother of the language being learned.
for pair, journey in LESSON_DATA["journeys"].items():
    name = CALL_DATA["grandmothers"][pair.split(":")[1]]["romanization"]
    journey["hubs"][-1].update(
        activity="call",
        concept_ids=[],
        title="Your spoken journey",
        context=f"Finish with a phone call to {name} that brings the journey together.",
    )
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
    pace: float | None = Field(default=None, ge=0.5, le=1.5)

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
    language_code: Literal["hi-IN", "te-IN", "ta-IN", "kn-IN", "ml-IN", "bn-IN"]
    expected_character: str = Field(min_length=1, max_length=4)

SPEAKERS_BY_TARGET = {
    "te-IN": "tarun_te_narration",
    "hi-IN": "simran_hi_social_energetic",
    "ta-IN": "meenakshi_ta_narration",
    "kn-IN": "chaitra_kn_conversation",
    "bn-IN": "roopa_bn_conversational",
    "mr-IN": "ritu_mr_narration",
    "gu-IN": "pooja_gu_conversational",
    "ml-IN": "anagha_ml_companion",
    "od-IN": "barsha_or_stories",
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

def native_match_score(heard, target):
    # Keeps letters, vowel signs and digits of any script.
    normalize = lambda text: "".join(
        char for char in unicodedata.normalize("NFC", text)
        if unicodedata.category(char)[0] in "LMN"
    )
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
def lessons(mother_tongue: str = "hi-IN", target: str = "te-IN"):
    if mother_tongue not in LANGUAGE_NAMES or target not in LANGUAGE_NAMES:
        raise HTTPException(status_code=400, detail="Unsupported language code")
    if mother_tongue == target:
        raise HTTPException(status_code=400, detail="Choose two different languages")
    if not lesson_pair_is_complete(mother_tongue, target):
        raise HTTPException(status_code=404, detail="Lesson pair not found")

    units = []
    for unit in LESSON_DATA["units"]:
        nodes = []
        for concept in unit["concepts"]:
            source = concept["languages"][mother_tongue]
            destination = concept["languages"][target]
            node = {
                "id": concept["id"],
                "target_text": destination["text"],
                "meaning": source["text"],
                "sound_focus": destination["romanization"],
                "pronunciation_hint": destination["pronunciation_hints"][mother_tongue],
            }
            parallel_note = concept.get("parallel_notes", {}).get(
                f"{mother_tongue}:{target}"
            )
            if parallel_note:
                node["parallel_note"] = parallel_note
            nodes.append(node)
        units.append({"id": unit["id"], "title": unit["title"], "nodes": nodes})

    return {
        "mother_tongue": mother_tongue,
        "mother_tongue_name": LANGUAGE_NAMES[mother_tongue],
        "target": target,
        "target_name": LANGUAGE_NAMES[target],
        "units": units,
        "grandmother": CALL_DATA["grandmothers"][target],
        "journey": {
            **LESSON_DATA["journeys"][f"{mother_tongue}:{target}"],
            "hubs": [
                {
                    **hub,
                    "available": bool(hub["concept_ids"]) or hub.get("activity") == "call",
                    **(
                        {"phrase_count": len(CALL_DATA["turns"])}
                        if hub.get("activity") == "call" else {}
                    ),
                }
                for hub in LESSON_DATA["journeys"][f"{mother_tongue}:{target}"]["hubs"]
            ],
        },
    }

def lesson_pair_is_complete(mother_tongue: str, target: str) -> bool:
    concepts = [
        concept
        for unit in LESSON_DATA["units"]
        for concept in unit["concepts"]
    ]
    language_data_complete = bool(concepts) and all(
        all(
            isinstance(language_data, dict)
            and isinstance(language_data.get("text"), str)
            and language_data["text"].strip()
            and isinstance(language_data.get("romanization"), str)
            and language_data["romanization"].strip()
            for language_data in (
                concept.get("languages", {}).get(mother_tongue),
                concept.get("languages", {}).get(target),
            )
        )
        and isinstance(
            concept["languages"][target].get("pronunciation_hints", {}).get(mother_tongue),
            str,
        )
        and concept["languages"][target]["pronunciation_hints"][mother_tongue].strip()
        for concept in concepts
    )
    if not language_data_complete:
        return False

    journey = LESSON_DATA.get("journeys", {}).get(
        f"{mother_tongue}:{target}"
    )
    hubs = journey.get("hubs") if isinstance(journey, dict) else None
    if (
        not isinstance(journey, dict)
        or not isinstance(journey.get("origin"), str)
        or not journey["origin"].strip()
        or not isinstance(journey.get("destination"), str)
        or not journey["destination"].strip()
        or journey["origin"] == journey["destination"]
        or not isinstance(hubs, list)
        or not hubs
    ):
        return False

    known_concept_ids = {concept.get("id") for concept in concepts}
    hub_ids = set()
    lesson_ids = set()
    has_playable_hub = False
    for hub in hubs:
        if not isinstance(hub, dict):
            return False
        hub_id = hub.get("id")
        lesson_id = hub.get("lesson_id")
        hub_concept_ids = hub.get("concept_ids")
        if (
            not isinstance(hub_id, str)
            or not hub_id.strip()
            or hub_id in hub_ids
            or not isinstance(hub.get("city"), str)
            or not hub["city"].strip()
            or not isinstance(hub.get("title"), str)
            or not hub["title"].strip()
            or not isinstance(hub.get("context"), str)
            or not hub["context"].strip()
            or not isinstance(lesson_id, str)
            or not lesson_id.strip()
            or lesson_id in lesson_ids
            or not isinstance(hub_concept_ids, list)
            or any(
                not isinstance(concept_id, str)
                or concept_id not in known_concept_ids
                for concept_id in hub_concept_ids
            )
            or not isinstance(hub.get("map_x"), int)
            or not 0 <= hub["map_x"] <= 1000
            or not isinstance(hub.get("map_y"), int)
            or not 0 <= hub["map_y"] <= 520
        ):
            return False
        hub_ids.add(hub_id)
        lesson_ids.add(lesson_id)
        has_playable_hub = has_playable_hub or bool(hub_concept_ids)

    return has_playable_hub

def build_call_phrase(entry, mother_tongue, target):
    concepts = {
        concept["id"]: concept["languages"]
        for unit in LESSON_DATA["units"]
        for concept in unit["concepts"]
    }
    selected = [
        concepts.get(phrase_id) or CALL_DATA["phrases"][phrase_id]
        for phrase_id in entry["concept_ids"]
    ]
    joiner = entry.get("joiner", " ")
    return {
        "text": joiner.join(item[target]["text"] for item in selected),
        "romanization": " ".join(item[target]["romanization"] for item in selected),
        "meaning": joiner.join(item[mother_tongue]["text"] for item in selected),
        # Only replies need a hint; her lines have none.
        "hint": joiner.join(
            item[target].get("pronunciation_hints", {}).get(mother_tongue, "")
            for item in selected
        ),
        "needs_review": any(phrase_id not in concepts for phrase_id in entry["concept_ids"]),
    }

@app.get("/api/call")
def call(mother_tongue: str = "hi-IN", target: str = "te-IN"):
    if not lesson_pair_is_complete(mother_tongue, target):
        raise HTTPException(status_code=404, detail="Call not found for this pair")
    origin = LESSON_DATA["journeys"][f"{mother_tongue}:{target}"]["origin"]
    from_origin = {"concept_ids": [CALL_DATA["origin_replies"][origin]]}
    return {
        "mother_tongue": mother_tongue,
        "target": target,
        "speaker": CALL_DATA["speakers"][target],
        "turns": [
            {
                "id": turn["id"],
                "line": build_call_phrase(turn["line"], mother_tongue, target),
                "reply": build_call_phrase(
                    from_origin if turn["reply"].get("from_origin") else turn["reply"],
                    mother_tongue,
                    target,
                ),
            }
            for turn in CALL_DATA["turns"]
        ],
    }

@app.get("/api/lesson-pairs")
def lesson_pairs():
    return [
        {
            "mother_tongue": mother_tongue,
            "mother_tongue_name": LANGUAGE_NAMES[mother_tongue],
            "target": target,
            "target_name": LANGUAGE_NAMES[target],
            # Flight routes carry the machine-translated, unreviewed pairs.
            "beta": LESSON_DATA["journeys"][f"{mother_tongue}:{target}"].get("mode") == "flight",
        }
        for mother_tongue in LANGUAGE_NAMES
        for target in LANGUAGE_NAMES
        if mother_tongue != target
        and lesson_pair_is_complete(mother_tongue, target)
    ]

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
    pace = [] if req.pace is None else [req.pace]
    return {
        "audio_b64": sarvam_call(
            sarvam.speak, req.text, req.language_code, req.speaker, *pace
        )
    }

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

# For the script-practice letters, paired Kannada glyphs sit 0x80 code points
# after their Telugu equivalents; accept that common OCR script substitution.
TELUGU_SCRIPT_PRACTICE_GLYPHS = frozenset(
    "అఆఇఈఉఊఋఏఐఓఔ"
    "కఖగఘఙచఛజఝఞటఠడఢణతథదధనపఫబభమయరలవశషసహంః"
)
TELUGU_DEPENDENT_VOWEL_MARKS = frozenset(
    chr(code_point)
    for code_point in [
        *range(0x0C3E, 0x0C49),
        *range(0x0C4A, 0x0C4D),
        0x0C55,
        0x0C56,
    ]
    if unicodedata.category(chr(code_point)).startswith("M")
)
KANNADA_TO_TELUGU_SCRIPT_PRACTICE = {
    chr(ord(glyph) + 0x80): glyph
    for glyph in TELUGU_SCRIPT_PRACTICE_GLYPHS | TELUGU_DEPENDENT_VOWEL_MARKS
}


TELUGU_TO_KANNADA_SCRIPT_PRACTICE = {
    telugu: kannada for kannada, telugu in KANNADA_TO_TELUGU_SCRIPT_PRACTICE.items()
}
SCRIPT_BLOCK_STARTS = {
    "hi-IN": 0x0900,
    "bn-IN": 0x0980,
    "ta-IN": 0x0B80,
    "te-IN": 0x0C00,
    "kn-IN": 0x0C80,
    "ml-IN": 0x0D00,
}


@app.post("/api/script-practice/check")
def check_script_practice(req: ScriptCheckReq):
    start = SCRIPT_BLOCK_STARTS[req.language_code]
    expected_range = range(start, start + 0x80)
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

    def remove_telugu_vowel_marks(text):
        return "".join(
            character
            for character in text
            if character not in TELUGU_DEPENDENT_VOWEL_MARKS
        )

    normalized_recognized = normalize_indic_text(recognized)
    normalized_expected = normalize_indic_text(req.expected_character)
    exact_match = normalized_recognized == normalized_expected
    close_match = False
    if not exact_match and req.language_code == "kn-IN":
        close_match = "".join(
            TELUGU_TO_KANNADA_SCRIPT_PRACTICE.get(character, character)
            for character in normalized_recognized
        ) == normalized_expected
    if not exact_match and req.language_code == "te-IN":
        recognized_as_telugu = "".join(
            KANNADA_TO_TELUGU_SCRIPT_PRACTICE.get(character, character)
            for character in normalized_recognized
        )
        close_match = (
            recognized_as_telugu == normalized_expected
            and recognized_as_telugu != normalized_recognized
        )
        if not close_match:
            recognized_base = remove_telugu_vowel_marks(recognized_as_telugu)
            expected_base = remove_telugu_vowel_marks(normalized_expected)
            recognized_marks = [
                character
                for character in recognized_as_telugu
                if character in TELUGU_DEPENDENT_VOWEL_MARKS
            ]
            expected_marks = [
                character
                for character in normalized_expected
                if character in TELUGU_DEPENDENT_VOWEL_MARKS
            ]
            marks_are_prefix_related = (
                recognized_marks != expected_marks
                and (
                    recognized_marks == expected_marks[:len(recognized_marks)]
                    or expected_marks == recognized_marks[:len(expected_marks)]
                )
            )
            close_match = (
                recognized_base == expected_base
                and bool(recognized_base)
                and any(
                    unicodedata.category(character).startswith("L")
                    for character in recognized_base
                )
                and marks_are_prefix_related
            )
    return {
        "recognized_text": recognized,
        "correct": exact_match or close_match,
        "close_match": close_match,
    }

@app.post("/api/listen")
async def listen(
    file: UploadFile,
    target: str,
    target_language: str = "te-IN",
    mother_tongue: str = "hi-IN",
    native_text: str = "",
):
    if target_language not in LANGUAGE_NAMES or mother_tongue not in LANGUAGE_NAMES:
        raise HTTPException(status_code=400, detail="Unsupported language pair")

    heard = sarvam_call(sarvam.listen, file.file, target_language)
    score = speech_match_score(heard, target)
    compared = heard
    # Machine-written romanizations can be wrong, so beta lessons also send the
    # native phrase and the learner is scored against the closer comparison.
    if native_text:
        try:
            file.file.seek(0)
            native_heard = sarvam.listen(file.file, target_language, mode="transcribe")
        except Exception:
            logger.warning("Could not transcribe in native script", exc_info=True)
        else:
            native_score = native_match_score(native_heard, native_text)
            if native_score > score:
                score, target, compared = native_score, native_text, native_heard
    passed = score >= PASS_THRESHOLD
    match_percentage = round(score * 100, 1)
    feedback = sarvam_call(
        sarvam.tutor_feedback,
        target,
        compared,
        LANGUAGE_NAMES[mother_tongue],
        passed,
        match_percentage,
    )
    return {
        "heard": heard,
        "score": score,
        "match_percentage": match_percentage,
        "passed": passed,
        "feedback": feedback,
    }

app.mount("/", StaticFiles(directory=str(Path(__file__).parent / "static"), html=True), name="static")
