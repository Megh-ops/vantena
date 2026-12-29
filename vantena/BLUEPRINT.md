# Vantena: product and technical blueprint

This blueprint separates what the prototype does today from the proposed
travel-journey learning product. Future items are design direction, not
implemented behavior.

## What exists today

- **Product:** a speaking-first language-learning prototype. Learners use a
  familiar language as a bridge to the target language and see its script
  after practice.
- **Lesson content:** the shared `data/lessons.json` holds stable concepts
  with native text, romanization, and pronunciation hints. Hindi ↔ Telugu uses
  railway routes. Hindi ↔ Tamil, Kannada, Malayalam, and Bengali are
  machine-translated beta pairs on flight routes, awaiting fluent-speaker
  review. Beta speaking checks also compare a native-script transcript.
- **Pair handling:** `/api/lesson-pairs` exposes only complete stored
  curricula; `/api/lessons` builds the existing response shape for a chosen
  direction. Other language codes exist for experimental on-demand scenario
  translation, but do not have a complete fixed lesson curriculum.
- **Practice:** target-language audio with Bulbul, microphone capture and
  Saaras transcription, a displayed transcript text-match percentage,
  105B feedback informed by that percentage, retries,
  phrase navigation, and custom phrase translation/practice.
- **Script practice:** paired tiles for all six scripts, letter audio on
  selection/press (not hover), tracing, optional handwriting recognition
  through Document AI, and device-local progress for recognized target
  letters, including known Kannada equivalents and vowel-mark OCR variants
  for Telugu.
- **Journey UI:** the airport-inspired journey is the home screen. Routes are
  configured separately for Hindi → Telugu (Delhi to Hyderabad) and Telugu →
  Hindi (Hyderabad to Delhi). The same schematic map adapts to phone screens,
  with compact, tappable destination markers. Only hubs with reviewed phrase
  content can be played; the other hubs remain visible as coming soon.
- **Progress and rewards:** entering an available lesson issues its
  city-to-city flight ticket before practice. Completing the lesson after
  visiting each phrase stamps that same ticket and saves its lesson/concept
  IDs plus a destination stamp in device-local storage. A separate speaking
  mastery stamp is awarded when every phrase's best speech-match score is
  strictly above 60%; the score is transcript text similarity, not acoustic
  pronunciation accuracy. Failed speech checks appear in the recap until
  passed. Reviewing a completed lesson does not duplicate rewards.
  Completing a lesson unlocks the next playable hub. Progress is separate
  for each direction and is not synced between devices.
- **Mascots:** Vee, an original travel-bird guide, introduces the next
  destination; Ollie the ostrich accompanies learners in lessons.
- **Call finale:** Hindi → Telugu ends at Hyderabad with a fixed four-turn
  "Call Ammamma" spoken roleplay, also openable from Journey as a demo.
- **Not implemented yet:** meaning checks, phrase construction, a Telugu →
  Hindi finale, account sync, and additional reviewed lesson content.

The interface has Journey, Recap & mistakes, and Learn the scripts tabs.
The journey is the default home and progression experience; the recap keeps
failed speaking checks and completed lessons available for review.

## Product direction

Make the journey the app's organizing structure. A learner picks a complete
language pair, sees a route relevant to that pair, visits places in order,
practices a short set of phrases at each stop, and earns a collectible when
they finish. The route should explain why a phrase is useful there; it should
not make the learner navigate a generic list of disconnected units.

### Travel theme decision

| Theme | Strengths | Trade-offs |
|---|---|---|
| **Rail journey** | Makes a sequence of Indian cities and everyday encounters feel natural; stations, vendors, directions, and local transport fit the current route idea. | Most natural for India-focused routes; routes need pair-specific geography and reviewed local details. |
| **Airport journey** | Passport stamps and flight tickets are clear collectibles; airports can support routes between far-apart regions and countries. | The airport metaphor is less connected to street-level scenes like bargaining, autos, and local food unless each stop is framed as a destination excursion. |

**Chosen direction:** use an airport-inspired map of India/the world with
pair-specific destination hubs. A hub is a learning destination, not a
claim that a real airport or direct commercial flight exists there. Preserve
the Delhi-to-Hyderabad city sequence as a Telugu-learning itinerary if it
fits the content, but model each language pair's origin, destination, and
intermediate hubs independently. Do not mix rail controls into the airport
interface.

Before a lesson, issue a physical-looking **flight ticket** for its
city-to-city leg. On completion, stamp that same ticket and add a
**destination passport stamp** to the learner's collection. Add one
**speaking mastery stamp** when every phrase's best transcript text-match
score is strictly above 60%; do not present this similarity score as
acoustic pronunciation accuracy.

### End-to-end learning loop

1. **Choose a complete pair.** Show only source → target pairs with complete
   reviewed lesson data.
2. **Preview the itinerary.** Show origin, destination, stop order, lesson
   focus, completion state, and a short local-context preview.
3. **Receive the lesson ticket.** Show an unstamped city-to-city ticket
   before the learner starts the lesson.
4. **Enter the next unlocked stop.** A lesson mascot introduces the
   situation and what the learner will be able to say.
5. **Practice a short phrase set.** Mix listening, meaning recognition,
   phrase construction, and speaking rather than showing a long phrase list.
6. **Get supportive feedback.** Explain one useful language point; retain the
   current text-match assessment limitation and do not label it a phonetic
   pronunciation score.
7. **Complete the lesson.** Stamp the issued ticket, add a passport stamp,
   add the optional speaking mastery stamp when eligible, and unlock the
   next lesson or hub.
8. **Revisit.** Keep failed speaking checks and completed lessons in Recap &
   mistakes; reviewing a phrase does not duplicate rewards. A final spoken
   roleplay can follow once its source content and evaluation behavior are
   designed.

### Pair-specific routes and content

Keep the language-neutral concept model, and make the itinerary an explicit
configuration for a language pair:

```text
language_pair
  source_language
  target_language
  origin
  destination
  ordered_hubs[]
    hub_id, place, lesson_ids[], destination_context
  lessons[]
    lesson_id, hub_id, lesson_focus, concept_ids[]
    local_context, cultural_notes[], ticket_id, stamp_id
```

Each concept continues to hold a stable ID and per-language native text and
romanization, with reviewed pronunciation hints for the supported learner
language. A route may reference only concepts that exist for the selected
pair. Do not invent translations or expose an incomplete pair as a complete
course. Add a new pair only after its concepts, romanizations, hints, route,
and cultural notes have been reviewed.

The existing Delhi → Hyderabad itinerary is a starting example, not a
template copied to every pair. A Telugu → Hindi course should have its own
origin, destination, and stop order; other target languages should receive
routes that make geographical and cultural sense for those languages.
Preserve the current phrases exactly during the data migration. Add missing
phrase concepts as a separate, reviewed content task.

### Culture and language comparisons

- Put a short **local context** at the point of use: the situation, a
  relevant etiquette cue, or a local term that helps the learner understand
  when the phrase is useful.
- Store culture notes with the stop or lesson they explain. Have
  knowledgeable speakers review sensitive, regional, or etiquette claims;
  avoid treating a whole region as culturally uniform.
- Compare actual phrase forms and usage. Distinguish shared meaning,
  grammatical patterns, and verified loanword/cognate history rather than
  assuming words are related because languages are geographically north or
  south.
- Hindi is Indo-Aryan and Telugu is Dravidian. Both have contact influences
  and loanwords; neither should be described as simply “Persian/Arabic” or
  “Sanskrit-based” as a complete account. Historical etymology notes need
  explicit review before appearing as facts in lessons.

### Phrase activity design

Build a reusable activity sequence from a lesson concept:

1. **Listen and notice:** phrase audio, meaning, and the reviewed
   familiar-script pronunciation guide.
2. **Connect meaning:** select a meaning or match a phrase to its situation.
3. **Build the phrase:** arrange word tiles, with tap-to-select and keyboard
   alternatives to drag-and-drop.
4. **Say it:** record the phrase and show transcript-based feedback with its
   known limitation.
5. **Use it in context:** a short, fixed roleplay assembled from reviewed
   lesson content; do not generate unreviewed curriculum text.

Use the mascot to guide attention, celebrate a correct step, and offer a
gentle retry prompt. Keep it decorative/supportive; do not let animation
obscure the phrase or replace clear text, audio controls, or accessible
feedback. The initial reward should be one collectible per completed stop,
not an elaborate economy.

### Mobile and desktop experiences

Share route data, lesson state, and APIs, but design the two layouts for
their actual input and screen space:

| Phone | Laptop/desktop |
|---|---|
| A focused destination journey with one prominent next-lesson action. | A map/globe overview where destination hubs and progress are visible together. |
| One exercise card at a time; large controls and a persistent lesson action. | A lesson workspace can place the active phrase beside route progress or a lesson outline. |
| Touch-first selection and tile ordering; drag-and-drop is optional and has a tap alternative. | Mouse, keyboard, and optional drag-and-drop interactions. |
| Compact passport/ticket collection and bottom navigation if testing confirms it helps. | Passport and flight-ticket collection can use a side panel or dedicated overview. |

Do not treat desktop as a stretched phone page or phone as a compressed
desktop map. Use responsive layouts, but make interaction density and
navigation intentional for each device. Validate both with real browser
viewport testing before adding decorative polish.

### Progress and collectibles

The first implementation stores progress per language direction in
device-local storage. The next playable lesson is derived from the route
and completed lesson IDs rather than stored separately:

```text
language_pair_key
completedLessonIds[]
completedConceptIds[]
flightTickets[]
passportStamps[]
speechScores{}        # best transcript text-match score per lesson/concept
mistakes[]            # unresolved failed speaking checks
lastPracticeDate
```

Pair switching loads a separate progress record; revisiting a completed
lesson does not award duplicate rewards. A reset control is not implemented.
Account sync, streaks, XP, leaderboards, and social features are later
decisions. Script-writing progress is stored separately by target script,
also in device-local storage.

## Suggested implementation phases

1. **Foundation and journey shell — implemented:** per-pair airport-route
   data, complete-pair filtering, destination map/list, local ordered
   unlocks, flight tickets, destination and speaking-mastery passport
   stamps, recap/mistake review, device-local script-writing progress, and
   the Vee guide.
2. **Lesson interactions:** add meaning checks and phrase construction with
   accessible alternatives; preserve listen/speak and transcript feedback.
3. **Culture and pair expansion:** author and review missing destination
   lessons, local context, and new routes one complete pair at a time.
4. **Roleplay and sync:** add a final spoken roleplay only when its phrases
   and behavior are specified, then consider optional account-backed sync.

### Not in the first journey milestone

Do not expand all ten language codes into curricula at once, add account
systems or leaderboards, claim phonetic pronunciation scoring, or generate
unreviewed phrase/culture content. A reliable pair-specific route with a
complete lesson loop is a stronger first milestone.

## Current technical flow

## Page and lesson loading

```mermaid
flowchart TD
    A["Open Vantena"] --> B["Choose a language pair"]
    B --> C["GET /api/lesson-pairs"]
    C --> D["Choose a complete mother-tongue → target pair"]
    D --> E["GET /api/lessons?mother_tongue=...&target=..."]
    E --> F["Build response from shared concepts"]
    F --> G["Render cards with reviewed pronunciation hints"]
    G --> H["Show selected phrase"]
    H --> I{"Learner action"}
    I -->|Listen| J["POST /api/speak"]
    J --> K["Bulbul returns target-language audio"]
    I -->|Say it back| L["Record microphone for 3 seconds"]
    L --> M["POST /api/listen with audio and sound target"]
    M --> N["Saaras returns Romanized transcript"]
    N --> O["Calculate normalized transcript similarity"]
    O --> P["105B returns pronunciation cue"]
    P --> Q{"Similarity >= 30%?"}
    Q -->|Yes| R["Reveal target script; keep phrase visible"]
    Q -->|No| S["Show transcript and cue; allow unlimited retry"]
    S --> I
    R --> I
    I -->|Previous or Next| T["Show selected adjacent phrase"]
    T --> H
    I -->|Try your own phrase| U["POST /api/try-phrase"]
    U --> V["Transliterate Romanized input when selected"]
    V --> W["Mayura translates to native target script"]
    W --> X["Transliteration provides Romanized target for Say it like this"]
    X --> Y["Bulbul speaks target-language audio"]
    Y --> Z["Practice with Saaras and receive 105B feedback"]
    A -->|Learn the scripts tab| AA["Browse paired source and target letter tiles"]
    AA --> AB["Trace a tile and write it from memory"]
    AB --> AC["POST /api/script-practice/check"]
    AC --> AD["Sarvam Vision Parse reads handwritten PNG"]
```

`data/lessons.json` stores language-neutral concepts with per-language
native text and romanization, plus distinct railway or flight itineraries
keyed by language direction. Intermediate flight hubs carry placeholder city
names applied at startup. Reviewed pronunciation hints are attached to the target
phrase for each supported learner language. `/api/lesson-pairs` returns only
pairs with complete phrases and a valid itinerary; `/api/lessons` builds the
existing lesson response and its route for one requested direction. Hubs
reference stable concept IDs. Hubs with no reviewed phrase references are
shown as coming soon rather than translated or generated at runtime.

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

Implemented: ten lesson directions (two Hindi ↔ Telugu, eight beta),
pair-specific railway and flight itineraries, local lesson/concept/speech progress,
sequential hub unlocks, per-lesson flight tickets, destination and
speaking-mastery passport stamps, recap/mistake review, the Vee guide,
responsive desktop and phone maps, the existing three lesson units,
migrated phrase-level comparison notes, learner-script pronunciation hints,
language-matched Bulbul voices, Saaras transcription, text-based matching,
unlimited retries, manual navigation, custom phrase translation/practice,
script tiles with selection/press audio, device-local writing progress and
handwriting recognition, and 105B pronunciation cues with optional Bulbul
audio playback.

Still planned: reviewed phrases for unavailable hubs, fluent-speaker review of
the new call lines and beta lesson text, a Telugu → Hindi finale,
meaning checks, phrase building, and optional account-backed progress sync.
