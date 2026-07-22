# interviewBuddy

A local-only software engineering interview prep tool with voice interaction and Claude-generated feedback.

## How it works

- **Frontend** (React + Vite) handles voice: browser `SpeechRecognition` converts your spoken answer to text, `SpeechSynthesis` reads questions/feedback aloud.
- **Backend** (FastAPI) only ever exchanges text with the frontend — it never touches audio. It calls the Claude API to generate one interview question at a time (behavioral or system design), and to give feedback immediately after each answer.
- **SQLite** stores session history (questions, answers, feedback) locally for later review.

Frontend and backend are fully decoupled, talking over HTTP (`localhost:5173` ↔ `localhost:8000`).

## Flow

1. Backend generates a question via Claude (behavioral or system design).
2. You answer by voice.
3. Backend sends your transcript to Claude for feedback, tailored to question type.
4. You see feedback immediately, then move to the next question.
5. Past sessions are viewable in a read-only history view.

## Project structure

```
backend/    FastAPI app, SQLite, Claude API calls
frontend/   React + Vite, Web Speech API, Monaco editor
```

### Backend

- `app/main.py` — FastAPI app, CORS, routers
- `app/config.py` — loads `ANTHROPIC_API_KEY` from `.env`
- `app/models.py` / `app/db.py` — SQLite schema (`sessions`, `questions`, `answers`)
- `app/claude_client.py` — wraps the `anthropic` SDK
- `app/prompts.py` — question-generation and feedback prompts (behavioral vs. system design)
- `app/routers/` — `sessions.py`, `questions.py`
- `app/services/` — `question_service.py`, `feedback_service.py`

**Endpoints**

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/sessions` | Start a session |
| GET | `/api/sessions` | List past sessions |
| GET | `/api/sessions/{id}` | Full session detail |
| POST | `/api/sessions/{id}/next-question` | Generate next question |
| POST | `/api/questions/{id}/answer` | Submit answer, get feedback |
| POST | `/api/sessions/{id}/complete` | Mark session done |

### Frontend

- `src/hooks/useSpeechRecognition.ts`, `useSpeechSynthesis.ts` — Web Speech API wrappers
- `src/pages/` — `StartPage`, `SessionPage`, `HistoryPage`, `HistoryDetailPage`
- `src/components/` — `QuestionDisplay`, `VoiceRecorder`, `FeedbackPanel`
- `src/api/client.ts` — fetch wrapper (`VITE_API_BASE_URL`)

## Running locally

```bash
# backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add ANTHROPIC_API_KEY
uvicorn app.main:app --reload --port 8000

# frontend
cd frontend
npm install
cp .env.local.example .env.local   # VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

Open `http://localhost:5173` in Chrome (best Web Speech API support).

## v1 scope

Included: behavioral + system design questions, one at a time, immediate feedback, local session history.

Not included: coding/algorithm questions, code editor, auth/multi-user, cloud deployment, curated question bank, end-of-session report, editing past answers, difficulty/topic customization, streaming feedback, non-Chrome speech fallback.

## Claude model

Uses `claude-opus-4-8` with adaptive thinking.
