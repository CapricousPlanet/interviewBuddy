"""Implements LLMProvider deterministically, with no network and no API key."""

from collections.abc import Sequence

from app.domain.models import Feedback, Question, QuestionType

# The second implementation of the port (ADR-0002): it makes the whole app
# runnable and the contract suite runnable in CI without a credential. Nothing
# it returns comes from a model — never select it for real practice.

_CANNED: dict[QuestionType, Feedback] = {
    QuestionType.BEHAVIORAL: Feedback(
        strengths=(
            "You anchored the story in one specific week rather than describing a general habit.\n"
            "The outcome includes a process change that outlived the incident."
        ),
        improvements=(
            'You narrated in "we" throughout. Switch to "I" for the parts you personally did.\n'
            "You never said what would have happened otherwise. One sentence of stakes helps."
        ),
    ),
    QuestionType.SYSTEM_DESIGN: Feedback(
        strengths=(
            "Opening with capacity math before naming any component is the right order.\n"
            "You justified the cache from the working-set size rather than reflexively."
        ),
        improvements=(
            "You chose a sharding strategy without discussing what it costs you.\n"
            "Nothing about failure yet. Walk through what a user sees when a shard is unreachable."
        ),
    ),
}

_QUESTIONS: dict[QuestionType, str] = {
    QuestionType.BEHAVIORAL: (
        "Tell me about a time you disagreed with a technical decision your team had "
        "already committed to. What did you do?"
    ),
    QuestionType.SYSTEM_DESIGN: (
        "Design a URL shortener that serves 10k redirects per second with a 100:1 "
        "read-to-write ratio."
    ),
}


class StubProvider:
    """Canned, offline responses shaped exactly like the real provider's."""

    def generate_feedback(self, question: Question, answer_text: str) -> Feedback:
        return _CANNED[question.group]

    def generate_question(
        self, question_type: QuestionType, asked_so_far: Sequence[str]
    ) -> str:
        base = _QUESTIONS[question_type]
        return base if base not in asked_so_far else f"{base} (variation {len(asked_so_far)})"
