"""The interface services use to persist questions and attempts (ADR-0006)."""

from typing import Protocol

from app.domain.models import Answer, Feedback, Question, QuestionGroup, QuestionId, QuestionType


class AnswerRepository(Protocol):
    """Storage stated in domain objects, never in rows, cursors, or SQL."""

    def list_groups(self) -> list[QuestionGroup]:
        """Return the seeded categories, each with its question count."""
        ...

    def create_question(self, group: QuestionType, text: str) -> Question:
        """Store a new question in a category and return it."""
        ...

    def update_question(self, question_id: QuestionId, text: str) -> Question:
        """Change a question's description, leaving its group and answers untouched."""
        ...

    def delete_question(self, question_id: QuestionId) -> None:
        """Remove a question together with every answer row that references it."""
        ...

    def list_questions(self, group: QuestionType | None = None) -> list[Question]:
        """Return questions, optionally only those in one category."""
        ...

    def get_question(self, question_id: QuestionId) -> Question | None:
        """Return one question with all of its attempts, oldest → newest."""
        ...

    def add_answer(
        self, question_id: QuestionId, transcript: str, feedback: Feedback
    ) -> Answer:
        """Store one attempt's transcript and feedback in a single write."""
        ...
