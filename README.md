# interviewBuddy

A local-only software engineering interview prep tool. You answer spoken interview questions; Claude generates the questions and the feedback. Everything runs on your machine — no accounts, no cloud, no data leaving the box except the LLM API calls.

**Status: frontend and backend implemented.** Both sides of `contracts/openapi.yaml` exist. The frontend can still be run alone against its in-memory fake backend (`VITE_USE_MOCK_API=true`).

## How it works

- **Frontend** (React + Vite) owns all audio. Browser `SpeechRecognition` turns your spoken answer into text; `SpeechSynthesis` reads questions and feedback aloud.
- **Backend** (FastAPI) exchanges only text with the frontend — it never touches audio. It asks the LLM for one interview question at a time (behavioral or system design), and for feedback immediately after each answer.
- **SQLite** stores every question and answer attempt locally for later review.

Frontend and backend are decoupled over HTTP (`localhost:5173` ↔ `localhost:8000`).

## Flow

1. Backend generates a question (behavioral or system design).
2. You answer by voice.
3. Backend sends your transcript for feedback, tailored to the question type.
4. Feedback appears immediately; you can retry the same question or move to the next one.
5. Past questions and every past attempt at them are viewable in a read-only history view.

## Documentation

| Document | What it's for |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Principles, module boundaries, ports, config surface, secret hygiene |
| [docs/adr/](docs/adr/) | Dated, immutable records of *why* each structural decision was made |
| [specs/](specs/) | Living per-feature specs with acceptance criteria — the unit of work |
| [contracts/openapi.yaml](contracts/openapi.yaml) | Source of truth for the HTTP API; generates server models and TS client |
| [docs/traceability.md](docs/traceability.md) | Requirement ID → spec → test mapping |
| [CLAUDE.md](CLAUDE.md) | Guardrails loaded into every agent session |

## Project structure

```
backend/     FastAPI app — api/ services/ ports/ adapters/ domain/
frontend/    React + Vite, Web Speech API
contracts/   openapi.yaml (API source of truth)
docs/        architecture.md, adr/
specs/       one file per feature
```

## Running locally

Run both halves, in two terminals:

```bash
# backend  (http://localhost:8000)
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then fill in LLM_API_KEY
uvicorn app.main:build_app --factory --reload --port 8000

# frontend  (http://localhost:5173)
cd frontend
npm install
cp .env.local.example .env.local   # VITE_USE_MOCK_API=false
npm run dev
```

Open `http://localhost:5173` in Chrome (best Web Speech API support).

`uvicorn` takes `--factory` because `app.main:build_app` is a factory: importing
the module never demands a credential, only starting the server does. A missing
`LLM_API_KEY` fails at startup naming the *variable*, never printing a value.

### Without an API key

Set `LLM_PROVIDER=stub` to run the whole app offline against canned feedback —
useful for working on the UI, never for real practice, since nothing reaches a
model:

```bash
LLM_PROVIDER=stub uvicorn app.main:build_app --factory --reload --port 8000
```

The frontend has its own equivalent: `VITE_USE_MOCK_API=true` runs it against an
in-memory fake backend with seeded questions, reset on every page reload — no
backend process required at all.

### Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The default run is offline. `pytest -m network` additionally runs the
`LLMProvider` contract suite against the real Anthropic API, which needs
`LLM_API_KEY` and costs money.

## v1 scope

**In:** behavioral + system design questions, one at a time, immediate feedback, retrying a question, local answer history.

**Out:** coding/algorithm questions, code editor, auth/multi-user, cloud deployment, curated question bank, end-of-session report, editing past answers, difficulty/topic customization, streaming feedback, non-Chrome speech fallback.

## License

See [LICENSE](LICENSE).
