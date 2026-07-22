"""The interface services use to reach a language model (ADR-0002)."""

from collections.abc import Sequence
from typing import Protocol

from app.domain.models import Feedback, Question, QuestionType


class LLMProvider(Protocol):
    """Two task-shaped operations, stated in domain terms and never vendor terms."""

    def generate_question(
        self, question_type: QuestionType, asked_so_far: Sequence[str]
    ) -> str:
        """Return one new interview question of the given type."""
        ...

    def generate_feedback(self, question: Question, answer_text: str) -> Feedback:
        """Return feedback on one answer to one question."""
        ...
