"""Implements LLMProvider deterministically, with no network and no API key."""

from collections.abc import Sequence

from app.domain.models import Feedback, Question, QuestionType

# The second implementation of the port (ADR-0002): it makes the whole app
# runnable and the contract suite runnable in CI without a credential. Nothing
# it returns comes from a model — never select it for real practice.

_CANNED: dict[QuestionType, Feedback] = {
    QuestionType.BEHAVIORAL: Feedback(
        strengths=(
            "The process change you drove afterwards reached beyond your own team, "
            "which is real ownership at scope.\n"
            "You named the specific alignment conversation you had with a peer lead, "
            "not just what you personally executed."
        ),
        improvements=(
            "The result is stated as your team's output, not your influence on it — "
            "name the decision only you pushed for.\n"
            "There's no sign of a trade-off you made under ambiguity; a Staff answer "
            "shows the call, not just the task."
        ),
    ),
    QuestionType.SYSTEM_DESIGN: Feedback(
        strengths=(
            "You justified the cache from the working-set size and named the "
            "consistency model you were giving up, not just the component.\n"
            "Walking through what a client sees mid-failover is genuine failure-mode "
            "depth, not just naming that failure exists."
        ),
        improvements=(
            "You chose a sharding strategy without saying what alternative you "
            "rejected or why — a trade-off named isn't a trade-off justified.\n"
            "Nothing about how this holds at 10x, and no rollout or rollback story — "
            "a Staff answer thinks past the steady state."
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
