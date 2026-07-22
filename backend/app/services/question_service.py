"""Generates the next interview question for a category."""

from app.domain.models import QuestionType
from app.ports.answer_repository import AnswerRepository
from app.ports.llm_provider import LLMProvider


class QuestionService:
    """Owns which questions a category has already asked; the provider is stateless."""

    # No v1 screen invokes this, so contracts/openapi.yaml defines no endpoint for
    # it — adding one is a contract change (specs/frontend.md, "Still open").

    def __init__(self, repository: AnswerRepository, llm_provider: LLMProvider) -> None:
        self._repository = repository
        self._llm_provider = llm_provider

    def next_question(self, group: QuestionType) -> str:
        """Return one question text not already in the category's pool."""
        asked_so_far = [question.description for question in self._repository.list_questions(group)]
        return self._llm_provider.generate_question(group, asked_so_far)
