# Vantena: current flow blueprint

This document describes the implemented prototype, not the full product
roadmap. The current lesson is a fixed Hindi-to-Telugu Greetings unit
with five phrases.

## Page and lesson loading

```mermaid
flowchart TD
    A["Open Vantena"] --> B["GET /api/lessons"]
    B --> C["Load fixed phrase data"]
    C --> D["Render all phrase cards with reviewed pronunciation hints"]
    D --> E["Show current phrase; start at 1 of 5"]
    E --> F{"Learner action"}
    F -->|Listen| H["POST /api/speak"]
    H --> I["Bulbul returns phrase audio"]
    F -->|Say it back| J["Record microphone for 3 seconds"]
    J --> K["POST /api/listen with audio and sound target"]
    K --> L["Saaras returns Romanized transcript"]
    L --> M["Calculate normalized transcript similarity"]
    M --> N["105B returns pronunciation cue"]
    N --> O{"Similarity >= 30%?"}
    O -->|Yes| P["Reveal Telugu script; keep phrase visible"]
    O -->|No| Q["Show transcript and cue; allow unlimited retry"]
    Q --> F
    P --> F
    F -->|Previous or Next| R["Show selected adjacent phrase"]
    R --> E
```

## Speaking and feedback request

```mermaid
sequenceDiagram
    actor Learner
    participant Browser
    participant App as FastAPI app
    participant STT as Sarvam Saaras
    participant Tutor as Sarvam 105B Conversations

    Learner->>Browser: Record a 3-second response
    Browser->>App: POST /api/listen (audio, Romanized target)
    App->>STT: Transcribe in transliteration mode
    STT-->>App: Romanized transcript
    App->>App: Normalize transcript and target; calculate text similarity
    App->>Tutor: Request a gentle pronunciation cue
    Tutor-->>App: Short text feedback
    App-->>Browser: Score, transcript, pass state, and feedback
    alt Similarity is at least 30%
        Browser->>Learner: Show cue and reveal Telugu script
    else Similarity is below 30%
        Browser->>Learner: Show cue and allow another try
    end
    Learner->>Browser: Choose Previous or Next
    Browser->>Browser: Navigate without a retry limit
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

The current lesson stores `pronunciation_hint` values in its fixed data
instead of generating them from Romanized text at runtime. Experiments
with Sarvam's transliteration API produced inconsistent Hindi-script
pronunciations for these phrases. The API helper remains available, but
future lesson pairs should treat generated transliterations as drafts
for review by a fluent speaker before teaching them.

## Implemented versus planned

Implemented: fixed lesson data, Hindi-script pronunciation hints,
alternating Telugu Bulbul speakers, Saaras transcription, text-based
matching, unlimited retries, and 105B pronunciation cues on every
attempt. Manual navigation is available between phrases.

Not yet connected to the lesson flow: Mayura translations. Also planned
but not implemented: additional units and pairs, choice/build exercises,
XP and unlocks, spoken corrective feedback, and image-based lessons.
