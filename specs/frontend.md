# Spec: Frontend UI (question management, interview session, review)

Governing decisions: [ADR-0001](../docs/adr/0001-frontend-owns-all-audio.md)
(frontend owns audio), [ADR-0006](../docs/adr/0006-drop-session-grouping-allow-repeat-attempts.md)
(no practice-session grouping — history is per question).
Data shape: [specs/data-model.md](data-model.md). Ports: [architecture.md §3](../docs/architecture.md).

## Summary

Four screens, no more. Design principle: simple over impressive — plain
layout, no animation, no dashboard chrome. The two fixed categories
(`behavioral`, `system_design`) are a top-level nav, not a management
surface; question text is what's editable.

1. **Groups** — the two fixed categories, question counts, nothing else.
2. **Questions in group** — list of questions in the selected category; add
   / edit / delete a question; per question, two actions: Start and Review.
3. **Interview session** — answer one question (voice or text), get
   feedback, choose whether to save it.
4. **Review** — past attempts for one question, oldest → newest, read-only.

## Screens

### 1. Groups view (`/`)

- Lists exactly `behavioral` and `system_design` (from `list_groups`).
- Each row shows the group name and its question count.
- Clicking a group navigates to that group's question list.
- No create/rename/delete of groups — matches data-model.md's "not
  user-creatable in v1."

### 2. Question list (`/groups/:group`)

- Lists questions in the selected group (`list_questions(group=...)`),
  each with an attempt count (0 if never attempted).
- **Add question**: text field + submit → `create_question(group, text)`.
  Appears in the list immediately.
- **Edit question**: inline or modal text edit → `update_question(id, text)`.
- **Delete question**: confirm before calling `delete_question(id)` — this
  is destructive (cascades to all answers for that question) and
  irreversible, so it needs an explicit "delete this and N past attempts?"
  confirmation naming the attempt count.
- Each question row has two buttons:
  - **Start** → interview session screen for that question.
  - **Review** → review screen for that question (disabled/greyed out if
    attempt count is 0).

### 3. Interview session (`/groups/:group/questions/:id/session`)

Single-question flow, no session/run concept (ADR-0006) — this screen just
means "attempt this question once," and exiting it discards nothing already
saved.

1. Question text is shown and read aloud (`SpeechSynthesis`, per ADR-0001).
2. User answers by **voice or text** — a mic toggle button starts/stops
   `SpeechRecognition` into an editable transcript field; the same field
   accepts direct typing. Either path produces one transcript string.
   (Choosing text doesn't touch ADR-0001 — audio capture, when used, still
   happens entirely in the browser; text is just the no-audio path.)
3. Submit sends the transcript for feedback (backend `Feedback` call).
   Show a spinner and disable submit while in flight (non-functional
   target: p95 under 12s, per architecture.md §7).
4. Feedback (strengths + improvements) is displayed and read aloud.
5. User is asked: **save this attempt?** Yes → `add_answer(question_id,
   transcript, feedback)`, then return to the question list. No → discard,
   return to the question list without writing anything. Either choice may
   instead offer "retry" to re-answer the same question before deciding.

### 4. Review (`/groups/:group/questions/:id/review`)

- Read-only. Shows the question text, then every saved attempt
  (`get_question(id)`, already ordered oldest → newest) as: transcript,
  strengths, improvements, timestamp.
- No editing or deleting a past answer's transcript (README non-goal,
  unaffected by the question-level CRUD added here).
- Works fully offline — history never touches the network
  (architecture.md §7).

## Cross-cutting

- **Browser support**: Chrome only. Any other browser shows one explicit
  "unsupported browser" message in place of the app, rather than degrading
  silently (architecture.md §7).
- **Offline**: question/feedback generation calls fail with a clear "cannot
  reach the model provider" message; Groups/Questions/Review screens keep
  working since they only read local history.
- **No secrets in the frontend**: the LLM API key is never present in any
  response the frontend reads, per CLAUDE.md — nothing to guard against in
  the UI itself, but no `VITE_`-prefixed variable may ever carry it.

## Acceptance criteria

- Groups view shows exactly two groups with correct question counts.
- Creating, editing, and deleting a question is reflected in the question
  list without a page reload requirement beyond a normal re-fetch.
- Deleting a question requires confirmation and removes it (and its
  attempts) from both the question list and would 404 a stale Review link.
- Review button is disabled for a question with zero attempts.
- Starting a session and choosing "voice" produces the same submit path as
  typing text — the backend receives a transcript string either way.
- Declining to save an attempt results in no new row in `answers` (nothing
  visible on the next Review visit).
- Saving an attempt makes it appear in Review, ordered after all prior
  attempts.
- On a non-Chrome browser, the app shows the unsupported-browser message
  instead of a broken mic button.

## Out of scope

- Any multi-question "practice run" or end-of-session report (ADR-0006,
  README non-goal).
- Editing or deleting a saved answer's transcript/feedback after the fact —
  only the question text is editable, not past answers.
- Moving a question between groups (`update_question` changes text only).
- Non-Chrome speech fallback (README non-goal) — text input is the
  fallback, not alternate STT.
- Difficulty/topic customization, coding/algorithm questions, auth/multi-user
  (README non-goals, unchanged).

## Resolved during implementation

- `contracts/openapi.yaml` now exists and was authored before any frontend
  code, per CLAUDE.md's "change the contract first" rule.
- Getting feedback and saving an attempt are **two separate endpoints**
  (`POST /questions/:id/feedback`, then `POST /questions/:id/answers`). One
  combined call could not implement "decline to save writes nothing" — the row
  would already exist by the time the user was asked. The feedback endpoint
  persists nothing.
- `Feedback` carries `strengths` and `improvements` as two free-text strings,
  matching the `answers` columns in [data-model.md](data-model.md) exactly.
  Newlines within them are significant; the UI renders each line as a bullet.

## Still open

- No screen calls the backend's `generate_question`. Questions reach the pool
  only by the user typing them, so LLM question generation — which README and
  architecture.md both describe — has no route into the UI and no endpoint in
  the contract. Either v1 ships with manual entry only, or a "generate a
  question" action needs specifying here and adding to the contract.
