"""One suite every LLMProvider implementation must pass unchanged."""

import os
from datetime import datetime, timezone

import pytest

from app.adapters.llm.stub_provider import StubProvider
from app.config import LLM_API_KEY_NAME, Config
from app.domain.models import Question, QuestionType

QUESTION = Question(
    id=1,
    group=QuestionType.BEHAVIORAL,
    description="Tell me about a time you disagreed with a technical decision.",
    created_at=datetime.now(timezone.utc),
)

ANSWER = (
    "We had already picked Kafka for a pipeline sized for two hundred events a second. "
    "I owned on-call, disagreed in review, lost the vote, and committed anyway — but I "
    "instrumented broker time. Six weeks later I took twelve engineer-days of broker "
    "maintenance to the tech lead with an SQS migration plan. Pages dropped seventy percent."
)


def _anthropic_provider():
    """Build the network-backed provider, or skip when no key is configured."""
    api_key = os.environ.get(LLM_API_KEY_NAME, "").strip()
    if not api_key:
        pytest.skip(f"{LLM_API_KEY_NAME} is not set")
    from app.adapters.llm.anthropic_provider import AnthropicProvider

    config = Config.from_env()
    return AnthropicProvider(api_key=api_key, model=config.llm_model, effort=config.llm_effort)


@pytest.fixture(
    params=[
        pytest.param("stub", id="stub"),
        pytest.param("anthropic", id="anthropic", marks=pytest.mark.network),
    ]
)
def provider(request):
    return StubProvider() if request.param == "stub" else _anthropic_provider()


def test_generate_feedback_returns_both_fields_populated(provider):
    feedback = provider.generate_feedback(QUESTION, ANSWER)

    assert feedback.strengths.strip()
    assert feedback.improvements.strip()


def test_generate_feedback_never_leaks_the_credential(provider):
    feedback = provider.generate_feedback(QUESTION, ANSWER)

    secret = os.environ.get(LLM_API_KEY_NAME, "")
    if secret:
        assert secret not in feedback.strengths
        assert secret not in feedback.improvements


@pytest.mark.parametrize("question_type", list(QuestionType))
def test_generate_question_returns_a_non_empty_question(provider, question_type):
    question = provider.generate_question(question_type, asked_so_far=[])

    assert question.strip()


def test_generate_question_accepts_the_questions_already_asked(provider):
    already = ["Tell me about a time you disagreed with a technical decision."]

    question = provider.generate_question(QuestionType.BEHAVIORAL, asked_so_far=already)

    assert question.strip()
