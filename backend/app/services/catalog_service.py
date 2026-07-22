"""Serves the use cases that touch only local storage, never the model."""

from app.domain.errors import InvalidRequestError, NotFoundError
from app.domain.models import (
    Answer,
    Feedback,
    Question,
    QuestionGroup,
    QuestionId,
    QuestionType,
)
from app.domain.rules import clean_text
from app.ports.answer_repository import AnswerRepository


class CatalogService:
    """Question and attempt bookkeeping — browsable with no network at all."""

    def __init__(self, repository: AnswerRepository) -> None:
        self._repository = repository

    def list_groups(self) -> list[QuestionGroup]:
        return self._repository.list_groups()

    def list_questions(self, group: QuestionType) -> list[Question]:
        return self._repository.list_questions(group)

    def create_question(self, group: QuestionType, description: str) -> Question:
        return self._repository.create_question(group, self._description(description))

    def get_question(self, question_id: QuestionId) -> Question:
        return self._require(question_id)

    def update_question(self, question_id: QuestionId, description: str) -> Question:
        self._require(question_id)
        return self._repository.update_question(question_id, self._description(description))

    def delete_question(self, question_id: QuestionId) -> None:
        self._require(question_id)
        self._repository.delete_question(question_id)

    def add_answer(
        self, question_id: QuestionId, transcript: str, feedback: Feedback
    ) -> Answer:
        self._require(question_id)
        return self._repository.add_answer(
            question_id, self._transcript(transcript), feedback
        )

    def _require(self, question_id: QuestionId) -> Question:
        question = self._repository.get_question(question_id)
        if question is None:
            raise NotFoundError(f"No question with id {question_id}.")
        return question

    @staticmethod
    def _description(description: str) -> str:
        try:
            return clean_text(description, what="A question")
        except ValueError as error:
            raise InvalidRequestError(str(error)) from None

    @staticmethod
    def _transcript(transcript: str) -> str:
        if not transcript.strip():
            raise InvalidRequestError("An attempt cannot be saved without a transcript.")
        return transcript
