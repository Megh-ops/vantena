# Vantena

**Learn a new Indian language through one you already know.**

Vantena is a speaking-first language-learning demo for Hindi ↔ Telugu.
Listen to a phrase, practice it using a familiar-script pronunciation
guide, and reveal the target script as you learn.

![Vantena illustrated learning path](vantena/static/lesson-flow.png)

## Try it

```bash
cd vantena
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your SARVAM_API_KEY to .env
uvicorn app:app --reload
```

Open <http://localhost:8000>. Without an API key the lesson content and
`/api/health` remain available; speech, translation, and transcription
return a clear configuration error.

## What works

- Greetings, introductions, and food/market lessons in both directions.
- Bulbul speech, Saaras speech practice, and 105B pronunciation cues.
- “Try your own phrase” uses Mayura for a colloquial translation,
  converts Romanized input into the learner's script first, and returns
  native-script translation, Romanized pronunciation, Bulbul audio, Saaras
  transcription, and 105B feedback that names a strength and a next step.
- A separate script-learning tab pairs Devanagari and Telugu letter tiles,
  with canvas tracing and optional handwritten-text recognition via
  Sarvam Document AI (Sarvam Vision).

The speech match is a text-similarity practice heuristic, not a phonetic
pronunciation score. See [the full project README](vantena/README.md) and
[the current-flow blueprint](vantena/BLUEPRINT.md).

## Deploy on Render

The repository includes a [Render Blueprint](render.yaml). Create a
Blueprint from this repository in Render and provide `SARVAM_API_KEY`
as a secret when prompted. Render will use `/api/health` for health checks.
