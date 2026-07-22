-- Local schema for the SQLite repository (specs/data-model.md).
--
-- Deleting this database file removes every group, question, and answer with
-- no partial state left behind: single-file semantics, architecture.md §7.

CREATE TABLE IF NOT EXISTS question_groups (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS questions (
    id          INTEGER PRIMARY KEY,
    group_id    INTEGER NOT NULL REFERENCES question_groups(id),
    description TEXT NOT NULL,
    created_at  TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS answers (
    id                    INTEGER PRIMARY KEY,
    question_id           INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    transcript            TEXT NOT NULL,
    feedback_strengths    TEXT NOT NULL,
    feedback_improvements TEXT NOT NULL,
    created_at            TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_answers_question_time ON answers(question_id, created_at);

-- The two categories are seeded, not user-creatable in v1.
INSERT OR IGNORE INTO question_groups (id, name) VALUES (1, 'behavioral');
INSERT OR IGNORE INTO question_groups (id, name) VALUES (2, 'system_design');
