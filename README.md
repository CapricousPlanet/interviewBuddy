# interviewBuddy

A local-only software engineering interview prep tool. You answer spoken interview questions; Claude generates the questions and the feedback. Everything runs on your machine — no accounts, no cloud, no data leaving the box except the LLM API calls.

**Status: frontend implemented; backend not started.** `contracts/openapi.yaml` and `frontend/` exist. `backend/` does not yet — until it does, run the frontend against its in-memory fake backend (`VITE_USE_MOCK_API=true`).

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

## Target project structure

```
backend/     FastAPI app — api/ services/ ports/ adapters/ domain/
frontend/    React + Vite, Web Speech API
contracts/   openapi.yaml (API source of truth)
docs/        architecture.md, adr/
specs/       one file per feature
```

## Running locally

The frontend runs today, with no backend, against a fake in-memory API:

```bash
cd frontend
npm install
cp .env.local.example .env.local   # then set VITE_USE_MOCK_API=true
npm run dev
```

Seeded questions and canned feedback, reset on every page reload. Nothing
reaches a model.

Once `backend/` exists, set `VITE_USE_MOCK_API=false` and run both:

```bash
# backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in LLM_API_KEY
uvicorn app.main:app --reload --port 8000

# frontend
cd frontend
npm run dev
```

Open `http://localhost:5173` in Chrome (best Web Speech API support).

## v1 scope

**In:** behavioral + system design questions, one at a time, immediate feedback, retrying a question, local answer history.

**Out:** coding/algorithm questions, code editor, auth/multi-user, cloud deployment, curated question bank, end-of-session report, editing past answers, difficulty/topic customization, streaming feedback, non-Chrome speech fallback.

## License

See [LICENSE](LICENSE).
