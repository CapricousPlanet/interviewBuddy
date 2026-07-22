"""Implements AnswerRepository over a single local SQLite file."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from app.domain.errors import NotFoundError
from app.domain.models import (
    Answer,
    Feedback,
    Question,
    QuestionGroup,
    QuestionId,
    QuestionType,
)
from app.domain.rules import in_attempt_order

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class SqliteAnswerRepository:
    """The only module in the codebase that speaks SQL."""

    def __init__(self, database_path: Path) -> None:
        self._path = database_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    # -- reads ------------------------------------------------------------

    def list_groups(self) -> list[QuestionGroup]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT g.id, g.name, COUNT(q.id) AS question_count
                  FROM question_groups g
             LEFT JOIN questions q ON q.group_id = g.id
              GROUP BY g.id, g.name
              ORDER BY g.id
                """
            ).fetchall()
        return [
            QuestionGroup(
                id=row["id"],
                name=QuestionType(row["name"]),
                question_count=row["question_count"],
            )
            for row in rows
        ]

    def list_questions(self, group: QuestionType | None = None) -> list[Question]:
        clause = "WHERE g.name = ?" if group is not None else ""
        parameters = (group.value,) if group is not None else ()
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT q.id, q.description, q.created_at, g.name AS group_name,
                       (SELECT COUNT(*) FROM answers a WHERE a.question_id = q.id)
                           AS attempt_count
                  FROM questions q
                  JOIN question_groups g ON g.id = q.group_id
                  {clause}
              ORDER BY q.created_at, q.id
                """,
                parameters,
            ).fetchall()
        return [self._question(row) for row in rows]

    def get_question(self, question_id: QuestionId) -> Question | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT q.id, q.description, q.created_at, g.name AS group_name
                  FROM questions q
                  JOIN question_groups g ON g.id = q.group_id
                 WHERE q.id = ?
                """,
                (question_id,),
            ).fetchone()
            if row is None:
                return None
            answer_rows = connection.execute(
                """
                SELECT id, question_id, transcript, feedback_strengths,
                       feedback_improvements, created_at
                  FROM answers
                 WHERE question_id = ?
              ORDER BY created_at, id
                """,
                (question_id,),
            ).fetchall()
        attempts = in_attempt_order(self._answer(answer_row) for answer_row in answer_rows)
        return self._question(row, attempts=attempts)

    # -- writes -----------------------------------------------------------

    def create_question(self, group: QuestionType, text: str) -> Question:
        created_at = _now()
        with self._connect() as connection:
            group_row = connection.execute(
                "SELECT id FROM question_groups WHERE name = ?", (group.value,)
            ).fetchone()
            if group_row is None:
                raise NotFoundError(f"No question category named {group.value!r}.")
            cursor = connection.execute(
                "INSERT INTO questions (group_id, description, created_at) VALUES (?, ?, ?)",
                (group_row["id"], text, created_at.isoformat()),
            )
            question_id = int(cursor.lastrowid or 0)
        return Question(
            id=question_id,
            group=group,
            description=text,
            created_at=created_at,
            attempt_count=0,
        )

    def update_question(self, question_id: QuestionId, text: str) -> Question:
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE questions SET description = ? WHERE id = ?", (text, question_id)
            )
            if cursor.rowcount == 0:
                raise NotFoundError(f"No question with id {question_id}.")
        updated = self.get_question(question_id)
        assert updated is not None  # just updated it under the same single writer
        return updated

    def delete_question(self, question_id: QuestionId) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM answers WHERE question_id = ?", (question_id,))
            cursor = connection.execute("DELETE FROM questions WHERE id = ?", (question_id,))
            if cursor.rowcount == 0:
                raise NotFoundError(f"No question with id {question_id}.")

    def add_answer(
        self, question_id: QuestionId, transcript: str, feedback: Feedback
    ) -> Answer:
        created_at = _now()
        with self._connect() as connection:
            exists = connection.execute(
                "SELECT 1 FROM questions WHERE id = ?", (question_id,)
            ).fetchone()
            if exists is None:
                raise NotFoundError(f"No question with id {question_id}.")
            cursor = connection.execute(
                """
                INSERT INTO answers (question_id, transcript, feedback_strengths,
                                     feedback_improvements, created_at)
                     VALUES (?, ?, ?, ?, ?)
                """,
                (
                    question_id,
                    transcript,
                    feedback.strengths,
                    feedback.improvements,
                    created_at.isoformat(),
                ),
            )
            answer_id = int(cursor.lastrowid or 0)
        return Answer(
            id=answer_id,
            question_id=question_id,
            transcript=transcript,
            feedback=feedback,
            created_at=created_at,
        )

    # -- plumbing ---------------------------------------------------------

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _question(row: sqlite3.Row, attempts: tuple[Answer, ...] = ()) -> Question:
        keys = row.keys()
        attempt_count = row["attempt_count"] if "attempt_count" in keys else len(attempts)
        return Question(
            id=row["id"],
            group=QuestionType(row["group_name"]),
            description=row["description"],
            created_at=_parse(row["created_at"]),
            attempt_count=attempt_count,
            attempts=attempts,
        )

    @staticmethod
    def _answer(row: sqlite3.Row) -> Answer:
        return Answer(
            id=row["id"],
            question_id=row["question_id"],
            transcript=row["transcript"],
            feedback=Feedback(
                strengths=row["feedback_strengths"],
                improvements=row["feedback_improvements"],
            ),
            created_at=_parse(row["created_at"]),
        )


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
