# Spec: Data model (question groups, questions, answers)

Governing decisions: [ADR-0006](../docs/adr/0006-drop-session-grouping-allow-repeat-attempts.md)
(supersedes [ADR-0004](../docs/adr/0004-sqlite-behind-a-repository-port.md)).
Persistence sits behind the `AnswerRepository` port
([architecture.md §3](../docs/architecture.md)) — nothing outside
`adapters/persistence/` speaks SQL.

## Summary

There is no "practice session" grouping. The persisted shape is a flat pool
of questions, each tagged with a category, each carrying zero or more answer
attempts. Retrying a question is a supported action: every attempt is kept,
not overwritten.

## Entities

### `question_groups`

| Column | Type | Constraints |
|---|---|---|
| `id` | INTEGER | PK |
| `name` | TEXT | UNIQUE, NOT NULL |

Seed rows: `behavioral`, `system_design` — these mirror the existing
`QuestionType` enum values. Rows are not user-creatable in v1 (see Out of
scope).

### `questions`

| Column | Type | Constraints |
|---|---|---|
| `id` | INTEGER | PK |
| `group_id` | INTEGER | FK → `question_groups.id`, NOT NULL |
| `description` | TEXT | NOT NULL |
| `created_at` | TIMESTAMP | NOT NULL |

### `answers`

| Column | Type | Constraints |
|---|---|---|
| `id` | INTEGER | PK |
| `question_id` | INTEGER | FK → `questions.id`, NOT NULL |
| `transcript` | TEXT | NOT NULL |
| `feedback_strengths` | TEXT | NOT NULL |
| `feedback_improvements` | TEXT | NOT NULL |
| `created_at` | TIMESTAMP | NOT NULL |

No unique constraint on `question_id` — a question may have any number of
answer rows, one per attempt. `feedback_strengths` and `feedback_improvements`
are always written together with `transcript` in the same `add_answer` call;
there is no code path that inserts a transcript without feedback or feedback
without a transcript.

Index: `(question_id, created_at)` on `answers`, to fetch one question's
attempt history in chronological order without a full scan.

## Illustrative schema (not the literal file — `adapters/persistence/schema.sql` doesn't exist yet)

```sql
CREATE TABLE question_groups (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE questions (
    id          INTEGER PRIMARY KEY,
    group_id    INTEGER NOT NULL REFERENCES question_groups(id),
    description TEXT NOT NULL,
    created_at  TIMESTAMP NOT NULL
);

CREATE TABLE answers (
    id                     INTEGER PRIMARY KEY,
    question_id            INTEGER NOT NULL REFERENCES questions(id),
    transcript             TEXT NOT NULL,
    feedback_strengths     TEXT NOT NULL,
    feedback_improvements  TEXT NOT NULL,
    created_at             TIMESTAMP NOT NULL
);

CREATE INDEX idx_answers_question_time ON answers(question_id, created_at);
```

## Acceptance criteria

- Creating a question without a valid `group_id` fails.
- A question can receive more than one answer attempt; none overwrite prior
  attempts.
- Fetching a question's attempt history returns attempts ordered oldest → newest.
- An answer row is never created without both feedback fields populated
  (feedback and transcript are written atomically, in one `add_answer` call).
- Deleting the SQLite file removes all groups, questions, and answers with no
  partial state left behind (single-file semantics, per
  [architecture.md §7](../docs/architecture.md)).
- Filtering questions by group (`list_questions(group=...)`) returns only
  questions in that group.
- `update_question` changes a question's `description` and leaves its
  `group_id` and existing answers untouched.
- `delete_question` removes the question and all of its answer rows; no
  orphaned `answers` row can reference a deleted `question_id`.
- `update_question`/`delete_question` on a non-existent `question_id` fails
  rather than silently succeeding.

## Out of scope

- Editing or deleting a past answer's transcript after submission (README v1
  non-goal: "editing past answers").
- User-defined or arbitrary question groups — `question_groups` holds exactly
  the two seeded categories in v1; there is no curated/expandable question
  bank (README v1 non-goal: "curated question bank").
- Any notion of a practice "session" or "run" — explicitly removed by
  ADR-0006.
