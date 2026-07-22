"""Implements AnswerRepository over process memory, for tests and offline runs."""

from datetime import datetime, timezone
from itertools import count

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


class InMemoryAnswerRepository:
    """A first-class second implementation of the port, not a test convenience."""

    def __init__(self) -> None:
        self._questions: dict[QuestionId, Question] = {}
        self._answers: list[Answer] = []
        self._next_question_id = count(1)
        self._next_answer_id = count(1)

    def list_groups(self) -> list[QuestionGroup]:
        return [
            QuestionGroup(
                id=index,
                name=group,
                question_count=len(self.list_questions(group)),
            )
            for index, group in enumerate(QuestionType, start=1)
        ]

    def list_questions(self, group: QuestionType | None = None) -> list[Question]:
        questions = [
            self._with_count(question)
            for question in self._questions.values()
            if group is None or question.group == group
        ]
        return sorted(questions, key=lambda question: (question.created_at, question.id))

    def get_question(self, question_id: QuestionId) -> Question | None:
        question = self._questions.get(question_id)
        if question is None:
            return None
        attempts = in_attempt_order(
            answer for answer in self._answers if answer.question_id == question_id
        )
        return Question(
            id=question.id,
            group=question.group,
            description=question.description,
            created_at=question.created_at,
            attempt_count=len(attempts),
            attempts=attempts,
        )

    def create_question(self, group: QuestionType, text: str) -> Question:
        question = Question(
            id=next(self._next_question_id),
            group=group,
            description=text,
            created_at=_now(),
        )
        self._questions[question.id] = question
        return question

    def update_question(self, question_id: QuestionId, text: str) -> Question:
        existing = self._require(question_id)
        updated = Question(
            id=existing.id,
            group=existing.group,
            description=text,
            created_at=existing.created_at,
        )
        self._questions[question_id] = updated
        return self._with_count(updated)

    def delete_question(self, question_id: QuestionId) -> None:
        self._require(question_id)
        del self._questions[question_id]
        self._answers = [
            answer for answer in self._answers if answer.question_id != question_id
        ]

    def add_answer(
        self, question_id: QuestionId, transcript: str, feedback: Feedback
    ) -> Answer:
        self._require(question_id)
        answer = Answer(
            id=next(self._next_answer_id),
            question_id=question_id,
            transcript=transcript,
            feedback=feedback,
            created_at=_now(),
        )
        self._answers.append(answer)
        return answer

    def _require(self, question_id: QuestionId) -> Question:
        question = self._questions.get(question_id)
        if question is None:
            raise NotFoundError(f"No question with id {question_id}.")
        return question

    def _with_count(self, question: Question) -> Question:
        attempts = sum(1 for answer in self._answers if answer.question_id == question.id)
        return Question(
            id=question.id,
            group=question.group,
            description=question.description,
            created_at=question.created_at,
            attempt_count=attempts,
        )


def _now() -> datetime:
    return datetime.now(timezone.utc)
