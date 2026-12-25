# Vantena: current flow blueprint

This document describes the implemented prototype, not the full product
roadmap. The current lesson is a fixed Hindi-to-Telugu Greetings unit
with five phrases.

## Page and lesson loading

```mermaid
flowchart TD
    A["Open Vantena"] --> B["GET /api/lessons"]
    B --> C["Load fixed phrase data"]
    C --> D["POST /api/transliterate for each phrase"]
    D --> E["Show phrase 1 of 5"]
    E --> F{"Learner action"}
    F -->|Listen| G["POST /api/speak"]
    G --> H["Bulbul returns phrase audio"]
    F -->|Say it back| I["Record microphone for 3 seconds"]
    I --> J["POST /api/listen with audio and sound target"]
    J --> K["Saaras returns Romanized transcript"]
    K --> L{"Transcript similarity >= 30%?"}
    L -->|Yes| M["Reveal Telugu script; wait briefly"]
    L -->|No, attempts 1 or 2| N["Show transcript and 105B text tip"]
    N --> F
    L -->|No, attempt 3| O["Reveal Telugu script; wait briefly"]
    M --> P{"Another phrase?"}
    O --> P
    P -->|Yes| Q["Show next phrase"]
    Q --> F
    P -->|No| R["Show lesson complete"]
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
    alt Similarity is at least 30%
        App-->>Browser: Score and transcript; no tutor call
        Browser->>Browser: Reveal Telugu script and advance
    else Similarity is below 30%
        App->>Tutor: Request one gentle corrective tip
        Tutor-->>App: Short text feedback
        App-->>Browser: Score, transcript, and feedback
        alt Fewer than 3 attempts
            Browser->>Learner: Show feedback and allow another try
        else Third attempt
            Browser->>Browser: Reveal Telugu script and advance
        end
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

## Implemented versus planned

Implemented: fixed lesson data, transliteration, Bulbul phrase playback,
Saaras transcription, text-based matching, retry/progression behavior,
and 105B text feedback after misses.

Not yet connected to the lesson flow: Mayura translations. Also planned
but not implemented: additional units and pairs, choice/build exercises,
XP and unlocks, spoken corrective feedback, and image-based lessons.
