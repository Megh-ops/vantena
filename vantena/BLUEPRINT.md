# Vantena: current flow blueprint

This document describes the implemented prototype, not the full product
roadmap. It supports Hindi-to-Telugu and Telugu-to-Hindi lessons with
Greetings, Introductions, and Food & Market units, each with five phrases.

## Page and lesson loading

```mermaid
flowchart TD
    A["Open Vantena"] --> B["Choose a language pair"]
    B --> C["GET /api/lessons?target=selected-language"]
    C --> D["Load fixed phrase data"]
    D --> E["Render cards with reviewed pronunciation hints"]
    E --> F["Show selected phrase"]
    F --> G{"Learner action"}
    G -->|Listen| H["POST /api/speak"]
    H --> I["Bulbul returns target-language audio"]
    G -->|Say it back| J["Record microphone for 3 seconds"]
    J --> K["POST /api/listen with audio and sound target"]
    K --> L["Saaras returns Romanized transcript"]
    L --> M["Calculate normalized transcript similarity"]
    M --> N["105B returns pronunciation cue"]
    N --> O{"Similarity >= 30%?"}
    O -->|Yes| P["Reveal target script; keep phrase visible"]
    O -->|No| Q["Show transcript and cue; allow unlimited retry"]
    Q --> G
    P --> G
    G -->|Previous or Next| R["Show selected adjacent phrase"]
    R --> F
    G -->|Try your own phrase| S["POST /api/try-phrase"]
    S --> T["Transliterate Romanized input when selected"]
    T --> U["Mayura translates to native target script"]
    U --> V["Transliteration provides Romanized target for Say it like this"]
    V --> W["Bulbul speaks translated phrase"]
    W --> X["Practice with Saaras and receive 105B feedback"]
    A -->|Learn the scripts tab| Y["Browse paired Devanagari and Telugu letter tiles"]
    Y --> Z["Trace a tile and write it from memory"]
    Z --> AA["POST /api/script-practice/check"]
    AA --> AB["Sarvam Vision Parse reads handwritten PNG"]
```

`GET /api/health` is available without credentials and reports whether
Sarvam features are configured. Sarvam-dependent routes return HTTP 503
with setup instructions when `SARVAM_API_KEY` is missing.
Handwriting checks submit a single PNG as a Sarvam Document AI Parse job,
poll its status, and compare the recognized text with the selected glyph.
The image is submitted only when the learner asks to check their writing.

## Speaking and feedback request

```mermaid
sequenceDiagram
    actor Learner
    participant Browser
    participant App as FastAPI app
    participant STT as Sarvam Saaras
    participant Tutor as Sarvam 105B Conversations
    participant TTS as Sarvam Bulbul

    Learner->>Browser: Record a 3-second response
    Browser->>App: POST /api/listen (audio, Romanized target)
    App->>STT: Transcribe in transliteration mode
    STT-->>App: Romanized transcript
    App->>App: Normalize transcript and target, then calculate text similarity
    App->>Tutor: Request a gentle pronunciation cue
    Tutor-->>App: Short text feedback
    App-->>Browser: Score, transcript, pass state, and feedback
    alt Similarity is at least 30%
        Browser->>Learner: Show cue and reveal target script
    else Similarity is below 30%
        Browser->>Learner: Show cue and allow another try
    end
    Learner->>Browser: Choose Previous or Next
    Browser->>Browser: Navigate without a retry limit
    opt Learner requests spoken feedback
        Learner->>Browser: Select Play feedback
        Browser->>App: POST /api/speak with feedback and learner language
        App->>TTS: Synthesize using a learner-language voice
        TTS-->>App: Base64 WAV audio
        App-->>Browser: Audio payload
        Browser->>Learner: Play feedback audio
    end
```

## Assessment boundary

The lesson's `sound_focus` is compared against Saaras's Romanized
transcript after lowercasing and removing non-ASCII letters. The app
uses `SequenceMatcher` to calculate a text-similarity ratio. This is a
prototype heuristic, not an acoustic or phonetic pronunciation score.

Saaras's transcribe response includes `transcript` and can include
`language_probability` when language detection is requested. That
probability is confidence in the detected language, not confidence that
the learner pronounced the phrase correctly. The current adapter uses
the transcript and does not use `language_probability`.

Fixed lessons store `pronunciation_hint` values in their data instead of
generating them from Romanized text at runtime. Experiments
with Sarvam's transliteration API produced inconsistent results for
these phrases. The API helper remains available, but future lesson pairs
should treat generated transliterations as drafts for review by a
fluent speaker before teaching them.

## Implemented versus planned

Implemented: both lesson pairs and all three units, pronunciation hints
in each learner's script, language-matched Bulbul voices, Saaras
transcription, text-based matching, unlimited retries, manual navigation,
custom phrase translation/practice, script tiles with handwritten
recognition, and 105B pronunciation cues with optional Bulbul audio
playback.

Still planned: additional language pairs, choice/build exercises, XP and
unlocks, and image-based lessons.
