# AI Interview Copilot — Junior DevOps / DevSecOps / SRE

A local AI-powered interview trainer and copilot for Junior DevOps, DevSecOps, and SRE
interviews. Turns a spoken or typed interview question into a classified, coached,
bilingual (Arabic/English) answer with key points, likely follow-ups, and common
mistakes — and can score a candidate's own answer against a reference in Training Mode.
**Copilot Mode** listens continuously (microphone or shared system/tab audio) during a
real interview and surfaces a coached answer automatically as soon as it detects a
complete question, without transcribing filler or transition talk into an LLM call.

**Current state:** backend (FastAPI, 72 passing tests) + a Next.js frontend with three
flows — an Analyze console (`/`), a Training Mode console (`/evaluate`), and a Copilot
Mode console (`/copilot`). Everything works end-to-end today, including live microphone
and system/tab audio capture via local, offline Whisper transcription. Production
deployment uses Next.js `output: "export"` (static export) served by the FastAPI
process itself, so a single port hosts both the UI and the API — the recommended
topology for Replit.

## Architecture

### Core pipeline (Analyze / Training Mode)

```
Audio (mic or file upload)
  │
  ▼
Speech-to-Text (Whisper, local via faster-whisper — POST /api/interview/transcribe)
  │
  ▼
Transcript + whisper_language
  │
  ▼
Language Detection (Whisper hint is PRIMARY; Arabic-character-ratio heuristic is a
                     fallback used only when no Whisper hint is available —
                     NEVER decided by the LLM)
  │
  ▼
Question Classification (LLM: category/subcategory/type/difficulty)
  │
  ▼
Deterministic STAR Rule (behavioral/soft_skills/certain SRE subcategories/
                          explicit "tell me about a time..." markers →
                          requires_star = true — NEVER decided by the LLM)
  │
  ▼
Knowledge Base Retrieval (local JSON question bank, keyword-overlap match)
  │
  ▼
Answer Generation (LLM, grounded in the KB match, respects response_language
                    and requires_star from above)
  │
  ▼
Pydantic Validation (every LLM output is validated before it ever
                      reaches the API response — no raw LLM output passed through)
  │
  ▼
FastAPI JSON response
```

The same separation applies to Evaluation (Training Mode): question + reference
answer + user's answer go in, a rubric-scored, Pydantic-validated result comes out —
the LLM is asked for a **comparative** rubric score, never a bare "rate this 1-10".

### Copilot Mode pipeline

Copilot Mode reuses the exact same backend endpoints (`/transcribe`, `/analyze`) —
there is no separate Copilot backend logic. What's new is entirely in the frontend:
a continuous capture loop with a cheap, deterministic gate in front of `/analyze` so
it's never called on every spoken fragment.

```
Interview / Meeting Audio
        │
        ▼
Audio Source (frontend/lib/audioSource.ts)
  MicrophoneSource  │  SystemAudioSource (getDisplayMedia, tab/system audio)
        │
        ▼
Segment Recorder (frontend/lib/useCopilot.ts — ~4s rolling segments via MediaRecorder)
        │
        ▼
POST /api/interview/transcribe  →  transcript segment + whisper_language
        │
        ▼
Rolling Transcript Buffer (accumulates segments since the last resolved question)
        │
        ▼
Speech-Readiness Detection (frontend/lib/copilotService.ts — deterministic, NO LLM call here)
  ├── "transition" → transition/small-talk phrase → discard buffer, keep listening
  ├── "pending"    → too short / likely mid-sentence → keep accumulating
  └── "question"   → enough content to respond to → clear buffer, proceed
        │
        ▼
POST /api/interview/analyze  (same endpoint and pipeline as above)
        │
        ▼
Copilot UI (category, language, suggested answer, key points, strong point, follow-ups)
```

Detection is intentionally permissive: it responds to *whatever the interviewer
actually says* rather than only speech matching a specific question pattern.
Real interviewers phrase questions in more ways than any keyword list could
enumerate — this is especially true in Arabic, which has far more ways to ask
something than a fixed marker list can capture. So the heuristic only actively
filters out two things: recognizable transition/small-talk phrases ("let's
move on to...", "nice to meet you") and fragments too short to contain
anything analyzable (a few words with no sentence-ending mark). Everything
else — a full sentence, with or without a question mark, technical or
conversational — gets sent to `/analyze` once enough of it has accumulated
(either a sentence-ending mark, or a word-count threshold as a fallback for
runs of speech with no punctuation). This trades a few extra `/analyze` calls
on ordinary statements for not missing real questions — this was a deliberate
choice after testing showed a stricter, keyword-based version could miss
unusually phrased Arabic questions. It's still not an LLM call for the
detection step itself, so the loop stays cheap enough to run continuously.

## Requirements

- Python 3.12+
- Node.js 20+ (for the frontend)
- An Anthropic API key (only the Anthropic provider is implemented in this MVP;
  OpenAI/Gemini have interface stubs ready for later)
- Docker (optional, for containerized run)
- Internet access **once**, on the first spoken question, to download the Whisper
  model weights from Hugging Face (cached locally after that — fully offline from
  then on). Not required at all if you only use typed transcripts.

## Installation (local, no Docker)

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# then edit .env and set LLM_API_KEY=sk-ant-...
```

Frontend:

```bash
cd frontend
npm install
cp .env.local.example .env.local
# defaults to http://localhost:8000 — only edit if your backend runs elsewhere
```

## Environment variables

All in `backend/.env` (see `backend/.env.example` for the full annotated list):

| Variable | Default | Notes |
|---|---|---|
| `LLM_PROVIDER` | `anthropic` | Only `anthropic` is implemented; `openai`/`gemini` raise a clear "not implemented" error |
| `LLM_MODEL` | `claude-sonnet-4-6` | |
| `LLM_API_KEY` | *(empty)* | **Required** to actually call the LLM. Never hardcoded, never committed. |
| `LLM_TEMPERATURE_CLASSIFICATION` | `0.0` | Low — classification should be consistent |
| `LLM_TEMPERATURE_GENERATION` | `0.3` | Slightly higher — answers can vary in phrasing |
| `LLM_TEMPERATURE_EVALUATION` | `0.0` | Low — scoring should be consistent |
| `WHISPER_MODEL` | `base` | `tiny`/`base`/`small`/`medium`/`large-v3` — bigger is more accurate and slower |
| `WHISPER_DEVICE` | `cpu` | Set to `cuda` if you have a supported GPU |
| `WHISPER_COMPUTE_TYPE` | `int8` | `int8` is fast and accurate enough on CPU; use `float16` on GPU |
| `MAX_UPLOAD_BYTES` | `26214400` (25MB) | Upper bound on a single recorded question/answer |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma-separated |

## Running locally

Backend (terminal 1):

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

- Health check: `GET http://localhost:8000/api/health`
- Interactive API docs (Swagger UI): `http://localhost:8000/docs`

Frontend (terminal 2):

```bash
cd frontend
npm run dev
```

Open `http://localhost:3000`. The header shows a live backend-status dot — green
means the frontend can reach the API.

- `/` — **Analyze console**: speak or paste a question (Arabic or English), pick a
  mode (`--short` / `--detailed` / `--star`), get a structured, coached answer.
  Press "record", speak, press "stop recording" — the transcript fills in and
  analysis runs automatically.
- `/evaluate` — **Training mode**: enter or speak a question to get a reference
  answer, then record or type your own attempt and get a rubric-scored evaluation
  with a stronger version of your answer.
- `/copilot` — **Copilot mode**: pick a source (`--mic` or `--system-audio`), press
  "start copilot", and it listens continuously. The transcript panel shows what
  it's heard since the last resolved question; a structured answer appears
  automatically the moment it detects a complete question. Press "stop copilot" to
  end the session — the browser's mic/screen-share indicator confirms nothing is
  captured after that.

### Browser permissions for Copilot Mode

- **Microphone**: the browser will prompt for mic permission on first use of
  `--mic`. If previously denied, re-enable it from the site's permission settings
  (the padlock/site-info icon in the address bar) and reload.
- **System/tab audio**: `--system-audio` uses `getDisplayMedia`, which opens the
  browser's native screen/tab-share picker. You must explicitly check "share
  audio" in that picker — video is requested only because some browsers won't
  show the audio option otherwise, but the video track is immediately dropped and
  never transcribed. See [Limitations](#limitations--whats-next) for which
  browsers support this.

## Running with Docker

```bash
cp backend/.env.example backend/.env   # then fill in LLM_API_KEY
docker compose up --build
```

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:3000`

> **Docker status: configuration validated statically, not run.** There is no
> Docker daemon available in the environment this was built in, so `docker compose
> up` itself has not been executed. What *was* verified: `docker-compose.yml`
> parses as valid YAML with the expected `backend`/`frontend` services and their
> build contexts, and both Dockerfiles reference files that actually exist in the
> repo (`requirements.txt`, `app/`, `package.json`, etc.). Please run
> `docker compose build` yourself as the first real test — if anything surfaces,
> it's most likely a base-image or system-package issue that only shows up at
> actual build time.

## API examples

### `POST /api/interview/analyze`

Classifies a question and generates a coached answer. Works directly on transcript
text — no audio required.

```bash
curl -X POST http://localhost:8000/api/interview/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "transcript": "How would you troubleshoot a Kubernetes pod that keeps restarting?",
    "mode": "short"
  }'
```

```json
{
  "category": "kubernetes",
  "subcategory": "troubleshooting",
  "type": "technical",
  "language": "en",
  "difficulty": "junior",
  "requires_star": false,
  "answer": "I'd start with kubectl describe pod to check the Events section...",
  "key_points": ["kubectl describe pod", "kubectl logs --previous", "OOMKilled vs probe failure"],
  "follow_up_questions": ["What's the difference between a liveness and readiness probe?"],
  "common_mistakes": ["Restarting the pod before checking logs"],
  "strong_interview_point": "I collect evidence from events and logs before acting."
}
```

Arabic input works the same way — `response_language` is resolved deterministically
from the transcript, not guessed by the LLM:

```bash
curl -X POST http://localhost:8000/api/interview/analyze \
  -H "Content-Type: application/json" \
  -d '{"transcript": "احكيلي عن موقف اختلفت فيه مع زميلك في قرار تقني."}'
```

Technical terms (`kubectl`, `Pod`, `CrashLoopBackOff`, ...) stay in English inside
Arabic answers, matching how real Arabic-language DevOps interviews are actually
conducted.

### `POST /api/interview/evaluate`

Scores a candidate's answer comparatively against a reference answer (Training Mode).

```bash
curl -X POST http://localhost:8000/api/interview/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How would you troubleshoot a restarting pod?",
    "reference_answer": "Check kubectl describe pod and logs --previous for the termination reason...",
    "user_answer": "I would check the logs.",
    "language": "en"
  }'
```

```json
{
  "score": 5,
  "technical_correctness": 6,
  "completeness": 4,
  "communication": 6,
  "key_points_covered": ["checking logs"],
  "missing_points": ["kubectl describe pod for events", "OOMKilled vs probe failure distinction"],
  "strengths": ["Correctly identified logs as a starting point"],
  "improvements": ["Mention kubectl describe pod and the Events section", "Distinguish OOMKilled from probe failures"],
  "better_answer": "I'd start with kubectl describe pod to see the Events section, then check logs and logs --previous..."
}
```

### `POST /api/interview/transcribe`

Speech-to-text for a recorded question or answer. Runs entirely locally via
faster-whisper — audio never leaves the machine. Send the audio as multipart
form data.

```bash
curl -X POST http://localhost:8000/api/interview/transcribe \
  -F "audio=@question.webm;type=audio/webm"
```

```json
{
  "transcript": "How would you troubleshoot a Kubernetes pod that keeps restarting?",
  "whisper_language": "en"
}
```

Feed both fields straight into `/api/interview/analyze` as `transcript` and
`whisper_language` — this is exactly what the frontend's record button does. The
first call after starting the backend will be slow (downloading and loading the
Whisper model); every call after that reuses the cached, already-loaded model.

## Project structure

```
interview-copilot/
├── docker-compose.yml
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── tailwind.config.js         # console-inspired design tokens
│   ├── .env.local.example
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── globals.css
│   │   ├── page.tsx                # Analyze console
│   │   ├── evaluate/page.tsx       # Training Mode console
│   │   └── copilot/page.tsx        # Copilot Mode console
│   ├── components/
│   │   ├── NavHeader.tsx
│   │   ├── BackendStatus.tsx       # live health-check indicator
│   │   ├── ModeTabs.tsx
│   │   ├── StatusChip.tsx
│   │   ├── AnswerCard.tsx          # structured answer readout (RTL-aware) — reused by Copilot Mode
│   │   ├── ScoreCard.tsx           # evaluation rubric readout
│   │   ├── RecordButton.tsx        # mic capture toggle (Analyze/Training)
│   │   ├── ErrorPanel.tsx
│   │   └── copilot/
│   │       ├── CopilotConsole.tsx      # orchestrates the whole Copilot Mode page
│   │       ├── AudioSourceSelector.tsx # mic vs system/tab audio picker
│   │       ├── CopilotStatus.tsx       # mic/system-audio/listening indicators
│   │       ├── TranscriptPanel.tsx     # live rolling transcript buffer
│   │       └── CopilotAnswer.tsx       # thin wrapper around AnswerCard — no duplicated rendering
│   └── lib/
│       ├── api.ts                  # typed fetch wrappers for the backend (incl. transcribeAudio)
│       ├── types.ts                # mirrors the backend Pydantic schemas
│       ├── useRecorder.ts          # getUserMedia + MediaRecorder hook (single recording, Analyze/Training)
│       ├── audioSource.ts          # AudioSource abstraction: getMicrophoneStream / getSystemAudioStream
│       ├── useAudioSource.ts       # React hook wrapping audioSource.ts — selection + stream lifecycle
│       ├── copilotService.ts       # pure, deterministic question-detection heuristic (no LLM call)
│       ├── copilotService.test.ts  # vitest unit tests for the heuristic above
│       └── useCopilot.ts           # Copilot Mode orchestration: segment loop → transcribe → detect → analyze
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py                  # FastAPI app + routes
│   │   ├── config.py                # env-based Settings (pydantic-settings)
│   │   ├── models/
│   │   │   ├── enums.py             # Category, SreSubcategory, SoftSkillsSubcategory, ...
│   │   │   └── schemas.py           # Pydantic request/response schemas
│   │   ├── prompts/
│   │   │   ├── classification.py
│   │   │   ├── answer_generation.py
│   │   │   └── evaluation.py
│   │   ├── services/
│   │   │   ├── language_detector.py   # deterministic Arabic/English resolution (Whisper-primary)
│   │   │   ├── star_rules.py          # deterministic requires_star rule
│   │   │   ├── classifier.py          # orchestrates LLM classification + the two rules above
│   │   │   ├── answer_generator.py
│   │   │   ├── evaluator.py
│   │   │   ├── knowledge_base.py      # loads + retrieves from app/data/questions/*.json
│   │   │   ├── llm_provider.py        # Anthropic/OpenAI/Gemini provider abstraction
│   │   │   ├── whisper_transcriber.py # local, offline speech-to-text (faster-whisper)
│   │   │   └── json_utils.py          # safe LLM JSON extraction
│   │   └── data/questions/          # linux, aws, docker, kubernetes, terraform, cicd,
│   │                                 # git, monitoring, devsecops, sre, soft_skills, behavioral
│   └── tests/
│       ├── conftest.py              # FakeLLMProvider + FakeTranscriber — tests never call a real LLM or Whisper model
│       ├── test_language_detector.py
│       ├── test_star_rules.py
│       ├── test_schemas.py
│       ├── test_json_utils.py
│       ├── test_knowledge_base.py
│       ├── test_api_interview.py    # integration tests for /analyze and /evaluate
│       └── test_api_transcribe.py   # integration tests for /transcribe
```

## Testing

```bash
cd backend
source .venv/bin/activate
python -m pytest -q
```

Current status: **72 passed**, 0 failed. Tests never call a real LLM or load a real
Whisper model — the FastAPI integration tests inject a `FakeLLMProvider` and a
`FakeTranscriber` with pre-programmed responses, so the suite runs offline and
deterministically. Coverage includes:

- Arabic / English / mixed-language detection: Whisper-hint-primary resolution,
  locale-code normalization, and the character-ratio fallback for when no hint is
  available, including a documented edge case (a short Arabic sentence dominated by
  one long English technical term can lean English *only* when no Whisper hint is
  available — doesn't occur in the real pipeline, where Whisper always reports one)
- The deterministic STAR rule across every category/subcategory combination and
  explicit experience-based markers in both languages
- Every Pydantic schema's valid and invalid cases (e.g. evaluation score out of
  0–10 range, blank transcript, missing required fields)
- Safe JSON extraction from LLM output (markdown-fenced, prose-wrapped, malformed)
- Knowledge base loading and retrieval across all 12 categories and all `sre` /
  `soft_skills` subcategories
- End-to-end `/api/interview/analyze` and `/api/interview/evaluate`, including
  422 on invalid input and 502 (not a crash) on bad LLM output
- End-to-end `/api/interview/transcribe`, including empty-file (422), oversized-file
  (413), and transcription-failure (502, not a crash) cases

**Frontend:**

```bash
cd frontend
npm run build   # type-checks + production build — must succeed
npm test        # vitest — unit tests for the Copilot speech-readiness heuristic
```

Current status: **build passes**, **16/16 vitest tests pass**. The frontend has no
component-level test runner set up (no jsdom/testing-library) — build success is the
primary frontend check, per the project's existing convention. What *is* unit-tested
is `lib/copilotService.ts`, since it's pure, dependency-free logic where bugs would be
easy to miss visually (too permissive spams `/analyze` on every "okay"/"right"; too
strict misses real questions) and where "does it behave correctly" is exactly what a
fast, deterministic test can check without a browser. Coverage includes:

- A clear question is detected, with or without a trailing question mark
- A plain declarative statement (no question mark, no interrogative wording at all)
  is still treated as ready to respond to — by design, not just narrowly-phrased
  questions
- An unusually phrased question with no keyword-list marker is still detected —
  the case a strict keyword approach would miss
- A non-question transition/small-talk phrase ("let's move to another topic", "nice
  to meet you") is discarded, not analyzed — in both English and Arabic
- An Arabic question is detected, including one ending in the Arabic question mark
  (؟), and one with unusual phrasing matching no hardcoded Arabic marker at all
- A mixed Arabic/English technical question is detected
- Very short, low-content fragments ("okay yes") keep buffering instead of
  triggering analysis
- The word-count threshold and hard buffer cap both correctly force a decision
  rather than accumulating forever

Whisper-language-precedence, technical/behavioral/SRE classification, and STAR
determinism are backend concerns already fully covered by the 72 backend tests above
(`test_language_detector.py`, `test_star_rules.py`) — Copilot Mode reuses `/analyze`
unchanged, so there's nothing Copilot-specific to duplicate there. "No API key" and
"transcription failure" graceful handling are likewise already covered by
`test_api_interview.py` and `test_api_transcribe.py`, since Copilot Mode calls the
same two endpoints.

## How to add questions

Add an entry to the relevant file under `backend/app/data/questions/<category>.json`
following the existing shape:

```json
{
  "question": "...",
  "category": "sre",
  "subcategory": "capacity_planning",
  "difficulty": "junior",
  "expected_concepts": ["..."],
  "ideal_answer": "...",
  "key_points": ["..."],
  "follow_up_questions": ["..."],
  "common_mistakes": ["..."]
}
```

For `sre` and `soft_skills`, `subcategory` must be one of the closed enum values in
`app/models/enums.py` (`SreSubcategory`, `SoftSkillsSubcategory`). For every other
category, `subcategory` is a free-text lowercase slug. No code changes needed — the
knowledge base loads every `*.json` file under `app/data/questions/` automatically.

## How to add a new category

1. Add the value to the `Category` enum in `app/models/enums.py`.
2. If it needs a *closed* subcategory set (like `sre`/`soft_skills`), add a new enum
   and register it in `CLOSED_SUBCATEGORIES`.
3. If it should trigger the STAR rule under certain conditions, add that logic to
   `app/services/star_rules.py::requires_star`.
4. Add `backend/app/data/questions/<new_category>.json` with real questions.
5. Update the category list in this README's project structure and in
   `CLASSIFICATION_SYSTEM_PROMPT` if you want the LLM prompt docstring to mention it
   explicitly (it already reads the enum dynamically, so no code change is strictly
   required there).

## How to change LLM provider

The MVP only wires up Anthropic, but the interface is ready:

1. Implement the `complete()` method on `OpenAIProvider` / `GeminiProvider` in
   `app/services/llm_provider.py` (same signature as `AnthropicProvider.complete`).
2. Set `LLM_PROVIDER=openai` (or `gemini`) and the matching `LLM_MODEL` / `LLM_API_KEY`
   in `.env`.

No other file needs to change — `classifier.py`, `answer_generator.py`, and
`evaluator.py` all depend on the `LLMProvider` interface, not a concrete provider.

## Limitations / what's next

Per the agreed priority — **Working → Correct → Testable → Clean → then features** —
this pass added Copilot Mode on top of the already-working backend, Analyze console,
and Training Mode. Not yet built or genuinely limited:

- **System audio capture is a real browser-support minefield, by design of the Web
  platform, not something an MVP can paper over:**
  - Chrome/Edge (desktop): can share a specific browser **tab's** audio reliably.
    Whole-*system* audio capture depends on OS support and is inconsistent even
    within Chrome (varies by OS).
  - Firefox: `getDisplayMedia` does not support audio capture at all as of this
    writing — `--system-audio` will report itself unsupported and the UI falls back
    to suggesting the microphone.
  - Safari: no `getDisplayMedia` audio support either.
  - Practical implication: for a real Zoom/Meet/Teams interview, the most reliable
    setup today is **sharing the specific browser tab the call is running in** (if
    the call is browser-based) with "share audio" checked, on Chrome or Edge. A
    native desktop call app (not a browser tab) generally cannot have its audio
    captured this way at all — that would require an OS-level audio loopback
    (e.g. a virtual audio device), which is explicitly out of scope for this MVP
    per "no OS-specific hacks."
  - The microphone source works everywhere and is the reliable fallback — it
    captures your own voice; for a two-way conversation where you need the
    *interviewer's* words analyzed, system/tab audio is what's needed, with the
    caveats above.
- **Speech-readiness detection is deliberately permissive, which has its own trade-off.**
  It was widened from an earlier, stricter keyword-based version specifically because
  that version could miss real questions with unusual phrasing — especially in Arabic,
  which has more ways to ask something than any fixed marker list can capture. The
  trade-off: the copilot now also responds to ordinary declarative statements, not
  just questions, so it will occasionally generate an "answer" to something that
  wasn't really a question (e.g. the interviewer thinking out loud). The
  transition-phrase list and short-fragment threshold bound the worst cases (small
  talk, single-word filler) but don't eliminate every false trigger. If this proves
  too noisy in real use, the fix is a short explicit-negative list (phrases that
  should never trigger a response) rather than reverting to strict question-only
  matching, which is what caused the original problem.
- **Segment-based capture, not true voice-activity detection (VAD).** Audio is
  recorded in fixed ~4-second segments rather than triggered by actual silence
  detection. This is simple and reliable across browsers but means a question that
  spans a segment boundary takes an extra ~4s to fully resolve, and a fast talker
  might have a question detected slightly before they've finished a trailing
  clause. Real VAD (e.g. via the Web Audio API's `AnalyserNode` measuring energy
  levels) would tighten this but adds real complexity — reasonable next step, not
  done here.
- **OpenAI / Gemini providers** — interface stubs exist in `llm_provider.py`, not
  implemented.
- **Docker Compose end-to-end verification** — see the note in "Running with
  Docker" above: configuration validated statically, not run against a live
  daemon.
- **Whisper model download on first use** — the very first recording after a fresh
  install needs internet access once, to pull the model weights from Hugging Face
  (`WHISPER_MODEL=base` by default, a few hundred MB). After that it's cached
  locally (`~/.cache/huggingface` by default) and works fully offline. If that
  first download fails (blocked network, firewall), `/transcribe` returns a clean
  502 with an explanation instead of crashing — this was a real bug caught and
  fixed in the previous pass (see below).
- **Knowledge base depth** — each subcategory currently has 2 real, non-placeholder
  questions (enough to exercise retrieval and the pipeline end-to-end for every
  category/subcategory). Extending to 5–10 per subcategory is pure content work
  following the existing JSON shape — no code changes needed.

### Bugs found and fixed

While wiring up the real `/transcribe` endpoint (previous pass), model-loading
failures (e.g. no network access to download weights) were surfacing as unhandled
500s instead of the clean 502s every other error path returns —
`_load_model()`'s network call wasn't inside the try/except that wrapped the rest
of transcription. Fixed by wrapping model loading itself in the same
`TranscriptionError` handling, with a message that explains the one-time internet
requirement. Covered by
`test_api_transcribe.py::test_transcription_error_returns_502_not_crash`.

No new backend bugs were found while building Copilot Mode — it's frontend-only
and reuses the existing, already-tested `/transcribe` and `/analyze` endpoints
unchanged.
