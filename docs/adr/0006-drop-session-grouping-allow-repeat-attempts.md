# ADR-0006: Drop the `Session` grouping; allow repeat attempts per question

- **Status:** Accepted
- **Supersedes:** ADR-0004
- **Date:** 2026-07-22
- **Deciders:** project owner

## Context

ADR-0004 built persistence around a `Session` entity: a single sitting that
groups a sequence of questions, created with one fixed `QuestionType`, and
closed out with `complete_session`. That shape was designed before the actual
data model was worked through in detail.

Working through the data model surfaced two problems with it:

1. There is no requirement anywhere in `README.md`'s v1 scope for "start a
   run, ask N questions in it, close the run." The grouping that actually
   matters is by **category** (behavioral vs. system design), not by sitting.
2. A wanted feature — answering the same question more than once and getting
   fresh feedback each time — does not fit `add_answer(question_id, ...) ->
   Answer`, a signature that implies one answer per question.

## Decision

- `Session` is removed as a domain entity and as a persisted concept.
- `QuestionType` becomes a property of each `Question`, not of a session — a
  practice run can freely mix behavioral and system-design questions.
- `SessionRepository` is replaced by `AnswerRepository`:

  ```python
  class AnswerRepository(Protocol):
      def list_groups(self) -> list[QuestionGroup]: ...
      def create_question(self, group: QuestionType, text: str) -> Question: ...
      def list_questions(self, group: QuestionType | None = None) -> list[Question]: ...
      def get_question(self, question_id: QuestionId) -> Question | None: ...
      def add_answer(
          self, question_id: QuestionId, transcript: str, feedback: Feedback
      ) -> Answer: ...
  ```

  `get_question` returns a question with all of its answer attempts eagerly
  loaded, ordered oldest → newest — the same "no lazy loading, single-user
  local scale" reasoning ADR-0004 already used for sessions now applies to
  questions.
- `add_answer` keeps writing the transcript and its feedback in one call.
  ADR-0004's atomicity argument ("store the answer and its feedback as one
  method so it can be atomic internally") carries forward unchanged — it just
  no longer needs a `Session` to hang off of.
- `Feedback` is not a separate table. It is structured columns on `Answer`
  (see `specs/data-model.md`), written in the same insert as the answer.

## Consequences

**Positive**

- History browsing matches how the app is actually used: browse questions
  (optionally filtered by category), see every past attempt at a question.
- Retrying a question is a first-class, supported action instead of a future
  redesign.
- Removes a table (`sessions`) and a lifecycle (`create`/`complete`) that had
  no acceptance criteria driving it.

**Negative — accepted**

- `list_sessions()` and `complete_session()` no longer exist. Any future UI
  concept of "a practice run" (e.g. "you did 5 questions today") would need to
  be reconstructed from `answers.created_at` timestamps rather than read off
  a `Session` row — acceptable at v1 since no such view is in scope.
- A whole-session `QuestionType` filter is gone; the frontend now filters by
  category per question shown, which is a strictly smaller UI change than the
  one it replaces.

## Alternatives considered

- **Keep `Session`, add a `sessions` table alongside the 3-table proposal.**
  Rejected: it would satisfy the old port contract but add a concept
  (grouping-by-sitting) with no acceptance criterion behind it, which is
  exactly the kind of speculative structure CLAUDE.md's scope discipline
  rules out.
- **Keep one-answer-per-question, treat "retry" as overwriting the row.**
  Rejected: it silently discards history, which contradicts the "local
  session history" and "read-only history view" already promised in
  `README.md`.
