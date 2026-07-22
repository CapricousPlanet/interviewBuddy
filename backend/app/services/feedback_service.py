"""Produces feedback for one answer attempt, persisting nothing."""

from app.domain.errors import InvalidRequestError, NotFoundError
from app.domain.models import Feedback, QuestionId
from app.ports.answer_repository import AnswerRepository
from app.ports.llm_provider import LLMProvider


class FeedbackService:
    """The read-model-write-nothing half of the attempt flow (specs/frontend.md)."""

    def __init__(self, repository: AnswerRepository, llm_provider: LLMProvider) -> None:
        self._repository = repository
        self._llm_provider = llm_provider

    def feedback_for(self, question_id: QuestionId, transcript: str) -> Feedback:
        """Evaluate a transcript against its question. Writes nothing."""
        question = self._repository.get_question(question_id)
        if question is None:
            raise NotFoundError(f"No question with id {question_id}.")
        if not transcript.strip():
            raise InvalidRequestError("There's nothing to give feedback on yet.")
        return self._llm_provider.generate_feedback(question, transcript.strip())
