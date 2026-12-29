# Vantena

**Learn a new Indian language through one you already know. Speaking first; script later.**

Vantena (వంతెన, “bridge” in Telugu) is a Sarvam AI Hackathon prototype
for learning Indian languages through a familiar language. The demo
supports Hindi ↔ Telugu, plus beta pairs between Hindi and Tamil,
Kannada, Malayalam or Bengali.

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
   Romanized target and displays the text-match percentage. A match at or
   above 30% reveals the target script; this is transcript similarity, not
   acoustic pronunciation accuracy.
6. Every attempt receives a short, encouraging cue from Sarvam 105B
   Conversations, which receives the text-match percentage as transcript
   context. The learner can use Previous and Next to
   navigate at any time; attempts are not capped and phrases do not
   auto-advance. A button can read the feedback aloud in the learner's
   language using Bulbul.

Use **Change language** to pick a pair. Hindi ↔ Telugu follows a railway
route (Delhi → Hyderabad and back). Hindi ↔ Tamil, Kannada, Malayalam and
Bengali follow flight routes, drawn as dashed arcs with a plane, and are
labelled **Beta: machine translated** because their phrases have not had a
fluent-speaker review. The maps are schematic, not travel schedules, and the
intermediate cities on flight routes are placeholders. Script practice covers
all six languages.

For beta pairs, a recording is also transcribed in the target's native script
and compared with the native phrase; the closer of the two matches counts,
because machine-written romanizations can be wrong.

Corrections to machine-drafted phrases, romanizations and pronunciation hints live in
`data/lesson_corrections.json` and override `data/lessons.json` at startup, so
rerunning `generate_languages.py` does not undo them.

Choose an available destination to receive its city-to-city ticket
before the lesson. Complete the lesson by viewing each phrase and choosing
**Complete lesson**; the same ticket is stamped and a passport stamp is
saved. An additional speaking-mastery stamp is awarded when every phrase's
best speech-match score is strictly above 60%. This is based on transcript
text similarity, not acoustic pronunciation accuracy. Failed speaking checks
are saved to **Recap & mistakes** until a later check passes. Lesson progress,
recaps, and script-writing progress are stored on this device and separated
by language pair or target script; they do not sync to another device.
Reviewing a completed lesson does not duplicate its rewards.

Two mascots guide the learner: Vee, the travel bird, on the journey map and
Ollie the ostrich inside lessons.

See [BLUEPRINT.md](./BLUEPRINT.md) for the product direction, current
prototype inventory, phased roadmap, and Mermaid diagrams of the browser,
backend, and Sarvam request flows.

The **Try your own phrase** box accepts a phrase in the learner's language,
transliterates Romanized input into the learner's script when selected,
translates it colloquially into native target script with Mayura, displays
a Romanized “say it like this” line, plays target-language audio with
Bulbul, and checks a recording with Saaras plus a 105B cue that says what
went right and what to practice next.

The **Learn the scripts** tab shows each common sound in the learner's script
beside the target script (Devanagari, Telugu, Tamil, Kannada, Malayalam or
Bengali). A dash means the learner's script has no matching letter, and sounds
the target script lacks are left out, so Tamil has fewer tiles. It speaks the
target-script letter on selection and lets learners
trace and write it from memory. Letter audio plays only when a
learner selects a letter or presses its audio button. Correct writing checks
save learned letters on this device. An optional writing check sends the
learner's PNG to Sarvam Document AI (Sarvam Vision) as a handwritten Parse
job. That job is asynchronous and the result is a text-recognition practice
aid, not a handwriting-quality score. For Telugu practice, known Kannada
counterparts and OCR variants that differ only by a dependent vowel mark
count as close matches and save progress; unrelated letters and different
vowel marks still need another try.

## Phone call finale

Every route ends with a four-turn phone call with a grandmother, named in the
language being learned: नानी (Nani), అమ్మమ్మ (Ammamma), பாட்டி (Paati),
ಅಜ್ಜಿ (Ajji), അമ്മൂമ്മ (Ammoomma) or দিদা (Dida). It replaces the final stop
and unlocks after the stop before it; the **Call** button on the Journey screen
opens it at any time as a demo that does not save progress.

Each turn plays her line with a Bulbul voice for that language and records the
reply through the same Saaras check and 30% text-match threshold as the
lessons. A miss makes her repeat slowly and shows a hint; after two misses the
learner can continue. If speech or the microphone fails, the call can still be
continued. Finishing all turns (spoken or continued) stamps the finale ticket
and passport; ending early does not.

Turns live in `data/call_ammamma.json`, which references lesson concept ids or
its own `phrases`. Those phrases are marked `needs_review`: they, and the formal
address used by the grandmother, still need a fluent speaker's review. All
languages share the artwork in `static/ammamma.svg`, which can be replaced if it
keeps the `am-eyes-open`, `am-eyes-happy`, `am-mouth-rest` and `am-mouth-talk`
classes.

## Sarvam AI integration

- **Bulbul v4 Flash:** target-phrase text-to-speech with voices chosen per
  language (for example Tarun and Kavitha for Telugu, Meenakshi and Gokul
  for Tamil).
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

- Ten directions: Hindi ↔ Telugu, Tamil, Kannada, Malayalam and Bengali.
  The onboarding offers only pairs with complete phrase, romanization, and
  learner-script pronunciation data.
- Lesson content is stored once in `data/lessons.json` as units containing
  stable concepts. Each concept has native text and romanization by language,
  plus pronunciation hints for supported learner/target directions.
- The Hindi → Telugu railway journey runs Delhi → Agra → Bhopal → Nagpur →
  Warangal → Hyderabad, and Telugu → Hindi runs it in reverse. Flight routes
  join Delhi with Chennai, Bengaluru, Kochi or Kolkata. The last stop on
  every route is the phone call.
- Language-bridge notes compare selected phrases directly. They do not infer
  a phrase's history from a broad north/south language-family label.
- Five units: Greetings, Introductions, and Food & Market (five phrases
  each), plus Autos & Fares and Directions (three each).
- Custom phrase practice using Mayura and generated transliteration.
- One phrase displayed at a time, with manual Previous/Next controls.
- Listen, speak, encouraging text feedback with optional audio playback,
  and target-script reveal after a qualifying transcript match.

Fluent-speaker review of the beta pairs, meaning checks, phrase building,
and image-based lessons are future work. Lesson unlocks and
device-local tickets, completion/mastery stamps, recap mistakes, and
script-writing progress are implemented.

### Migrated phrase notes

The original files align across all 15 concepts; there are no concepts that
appear in only one direction. The supplied wording is retained. Two pairs
have a nuance worth reviewing with fluent speakers: Hindi `मैं विद्यार्थी हूँ`
is less explicitly feminine than Telugu `నేను విద్యార్థిని`, and Hindi
`बहुत स्वादिष्ट है` means “very tasty” while Telugu `చాలా బాగుంది` is closer
to “very good.” These are preserved rather than rewritten.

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
