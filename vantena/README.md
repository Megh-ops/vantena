# Vantena

**Learn a new Indian language through one you already know. Speaking first; script later.**

Vantena (వంతెన, “bridge” in Telugu) is a Sarvam AI Hackathon prototype
for learning Indian languages through a familiar language. The demo
supports Hindi speakers learning Telugu and Telugu speakers learning
Hindi.

## Why Vantena

Many language-learning apps introduce Indian languages through English
and put the target script at the start. Vantena instead uses the
learner's existing language as a bridge: listen to a phrase, see it
transliterated into a familiar script, understand its meaning, and try
to say it before the target script is revealed.

The target script becomes a reward for practicing the phrase rather
than a prerequisite for beginning.

## Current lesson flow

1. A lesson supplies target phrases, mother-tongue meanings,
   Romanized sound targets, and reviewed pronunciation hints in the
   learner's script.
2. The pronunciation hint is shown from lesson data. This avoids relying
   on inconsistent automatic transliteration for these fixed phrases.
3. Bulbul speaks the target phrase using voices selected for that
   language.
4. The learner records a short response; Saaras transcribes it in
   transliteration mode.
5. The prototype compares the normalized transcript with the lesson's
   Romanized target. A match at or above 30% reveals the target script.
6. Every attempt receives a short, encouraging pronunciation cue from
   Sarvam 105B Conversations. The learner can use Previous and Next to
   navigate at any time; attempts are not capped and phrases do not
   auto-advance. A button can read the feedback aloud in the learner's
   language using Bulbul.

Use **Switch language pair** to move between Hindi → Telugu and
Telugu → Hindi.

See [BLUEPRINT.md](./BLUEPRINT.md) for Mermaid diagrams of the current
browser, backend, and Sarvam request flows.

The **Try your own phrase** box accepts a phrase in the learner's language,
transliterates Romanized input into the learner's script when selected,
translates it colloquially into native target script with Mayura, displays
a Romanized “say it like this” line, plays target-language audio with
Bulbul, and checks a recording with Saaras plus a 105B cue that says what
went right and what to practice next.

The **Learn the scripts** tab pairs common Devanagari and Telugu sound
families, lets learners hear a selected letter, trace it, and write it from
memory. An optional writing check sends the learner's PNG to Sarvam
Document AI (Sarvam Vision) as a handwritten Parse job. That job is
asynchronous and the result is a text-recognition practice aid, not a
handwriting-quality score.

## Sarvam AI integration

- **Bulbul v4 Flash:** target-phrase text-to-speech. Telugu uses Tarun
  and Kavitha; Hindi rotates through Simran, Suman, Roopa, Ratan Social,
  and Shubh Stories Mixed.
- **Saaras v4:** speech-to-text in Romanized transliteration mode.
- **Transliteration API:** the backend helper supports transliteration,
  including Indic-to-Indic requests chained through English. The
  current lesson uses reviewed pronunciation hints because automatic
  Romanized-to-Hindi results were inconsistent.
- **Sarvam 105B Conversations:** a short, encouraging pronunciation cue
  on every attempt, including before a phrase advances.
- **Mayura:** translates learner-entered phrases in modern colloquial
  mode for the custom phrase practice flow.

### Assessment limitation

The current Saaras transcribe response provides a transcript, not a
pronunciation-confidence score. The app currently uses normalized text
similarity as a lightweight matching heuristic; it is not phonetic
assessment. The optional `language_probability` field concerns
language identification, not pronunciation correctness.

## Prototype scope

- Ten supported language choices: Hindi, Telugu, Tamil, Kannada, Bengali,
  Marathi, Gujarati, Malayalam, Odia, and Urdu.
- A bridge-themed city map with scenario stops for sugarcane juice, coconut
  water, cabs and autos, metro travel, hospitals, and schools.
- Scenario phrases are translated and transliterated through Sarvam Mayura
  and the transliteration API, then use the existing listen/speak loop.
- Two pairs: Hindi to Telugu and Telugu to Hindi.
- Three units—Greetings, Introductions, and Food & Market—with five
  phrases each per pair.
- Custom phrase practice using Mayura and generated transliteration.
- One phrase displayed at a time, with manual Previous/Next controls.
- Listen, speak, encouraging text feedback with optional audio playback,
  and target-script reveal after a qualifying transcript match.

Additional units and language pairs, XP/unlocking, listening choice,
phrase building, and image-based lessons are future work, not
implemented features.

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
