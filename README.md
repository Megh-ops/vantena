# Vantena

**Learn a new Indian language through one you already know.**

Vantena is a speaking-first, travel-themed language-learning demo built
with FastAPI and Sarvam AI. Listen to a phrase, practice it using a
familiar-script pronunciation guide, and reveal the target script as you
learn.

Hindi ↔ Telugu is the main pair. Hindi ↔ Tamil, Kannada, Malayalam and
Bengali are also available as **beta** pairs: their phrases are machine
translated and have not had a fluent-speaker review.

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

- A journey map for each of the ten directions: a railway route for
  Hindi ↔ Telugu and flight routes for the beta pairs.
- Lessons on greetings, introductions, food and market, fares, and
  directions, with Bulbul speech, Saaras speech practice, a text-match
  score, and Sarvam 105B pronunciation cues.
- Lesson tickets, passport stamps, a speaking-mastery bonus, and a
  **Recap & mistakes** tab, all saved on the device.
- A four-turn phone call with a grandmother as each route's finale.
- “Try your own phrase” uses Mayura for a colloquial translation,
  converts Romanized input into the learner's script first, and returns
  native-script translation, Romanized pronunciation, Bulbul audio, Saaras
  transcription, and 105B feedback that names a strength and a next step.
- A script-learning tab for all six scripts, with letter audio, canvas
  tracing, and optional handwritten-text recognition via Sarvam Document
  AI (Sarvam Vision).

The speech match is a text-similarity practice heuristic, not a phonetic
pronunciation score. See [the full project README](vantena/README.md) and
[the current-flow blueprint](vantena/BLUEPRINT.md).

## Deploy on Render

The repository includes a [Render Blueprint](render.yaml). Create a
Blueprint from this repository in Render and provide `SARVAM_API_KEY`
as a secret when prompted. Render will use `/api/health` for health checks.
