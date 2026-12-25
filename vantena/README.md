# Vantena

**Learn a new Indian language through one you already know. Speaking first; script later.**

Vantena (వంతెన, “bridge” in Telugu) is a Sarvam AI Hackathon prototype
for learning Indian languages through a familiar language. The current
demo focuses on Hindi speakers learning Telugu.

## Why Vantena

Many language-learning apps introduce Indian languages through English
and put the target script at the start. Vantena instead uses the
learner's existing language as a bridge: listen to a phrase, see it
transliterated into a familiar script, understand its meaning, and try
to say it before the target script is revealed.

The target script becomes a reward for practicing the phrase rather
than a prerequisite for beginning.

## Current lesson flow

1. A fixed lesson supplies Telugu phrases, Hindi meanings, Romanized
   sound targets, and reviewed Hindi-script pronunciation hints.
2. The pronunciation hint is shown from lesson data. This avoids relying
   on an inaccurate automatic Romanized-to-Hindi rendering for these
   fixed phrases.
3. Bulbul speaks the Telugu phrase.
4. The learner records a short response; Saaras transcribes it in
   transliteration mode.
5. The prototype compares the normalized transcript with the lesson's
   Romanized target. A match at or above 30% reveals the Telugu script.
6. Every attempt receives a short, encouraging pronunciation cue from
   Sarvam 105B Conversations. The learner can use Previous and Next to
   navigate at any time; attempts are not capped and phrases do not
   auto-advance.

See [BLUEPRINT.md](./BLUEPRINT.md) for Mermaid diagrams of the current
browser, backend, and Sarvam request flows.

## Sarvam AI integration

- **Bulbul:** target-phrase text-to-speech.
- **Saaras v4:** speech-to-text in Romanized transliteration mode.
- **Transliteration API:** the backend helper supports transliteration,
  including Indic-to-Indic requests chained through English. The
  current lesson uses reviewed pronunciation hints because automatic
  Romanized-to-Hindi results were inconsistent.
- **Sarvam 105B Conversations:** a short, encouraging pronunciation cue
  on every attempt, including before a phrase advances.
- **Mayura:** a helper exists in the client module, but is not yet
  connected to the web application; lesson meanings currently come
  from fixed data.

### Assessment limitation

The current Saaras transcribe response provides a transcript, not a
pronunciation-confidence score. The app currently uses normalized text
similarity as a lightweight matching heuristic; it is not phonetic
assessment. The optional `language_probability` field concerns
language identification, not pronunciation correctness.

## Prototype scope

- One fixed pair: Hindi to Telugu.
- One Greetings unit containing five phrases.
- One phrase displayed at a time, with manual Previous/Next controls.
- Listen, speak, encouraging feedback, and target-script reveal after a
  qualifying transcript match.

Additional units, selectable language pairs, XP/unlocking, listening
choice, phrase building, spoken feedback, and image-based lessons are
future work, not implemented features.

## Run locally

From this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add your `SARVAM_API_KEY` to `.env` and keep that file private. Then run:

```bash
uvicorn app:app --reload
```

Open <http://localhost:8000>.

## Tests

With the virtual environment active:

```bash
python -m unittest discover -s tests -v
```

The tests cover transcript matching and the listen endpoint without
making live Sarvam API calls. They also verify voice selection and the
Indic-to-Indic transliteration helper.

## Project brief

The judge-facing problem statement is in
[vantena-problem-blueprint-day1.txt](../vantena-problem-blueprint-day1.txt).
