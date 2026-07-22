"""Implements LLMProvider against the Anthropic Messages API."""

import json
import logging
from collections.abc import Sequence

import anthropic

from app.adapters.llm import prompts
from app.domain.errors import ProviderUnavailableError
from app.domain.models import Feedback, Question, QuestionType

logger = logging.getLogger(__name__)

# Every Anthropic-specific rule in this file is deliberately private to it: the
# port exposes none of it, and services know none of it (ADR-0002).
#
#   - adaptive thinking, and `output_config.effort` instead of `budget_tokens`
#     (`budget_tokens` returns a 400 on this model family)
#   - no temperature / top_p / top_k — they return a 400
#   - structured outputs instead of an assistant-turn prefill, which returns a 400
_MAX_TOKENS = 16000

_FEEDBACK_SCHEMA = {
    "type": "object",
    "properties": {
        "strengths": {"type": "string"},
        "improvements": {"type": "string"},
    },
    "required": ["strengths", "improvements"],
    "additionalProperties": False,
}

_QUESTION_SCHEMA = {
    "type": "object",
    "properties": {"question": {"type": "string"}},
    "required": ["question"],
    "additionalProperties": False,
}


class AnthropicProvider:
    """Turns two domain requests into two Messages API calls, and back again."""

    def __init__(self, api_key: str, model: str, effort: str) -> None:
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model
        self._effort = effort

    def generate_feedback(self, question: Question, answer_text: str) -> Feedback:
        payload = self._ask(
            system=prompts.FEEDBACK_SYSTEM_PROMPT,
            user=prompts.feedback_prompt(question.group, question.description, answer_text),
            schema=_FEEDBACK_SCHEMA,
        )
        return Feedback(
            strengths=payload["strengths"].strip(),
            improvements=payload["improvements"].strip(),
        )

    def generate_question(
        self, question_type: QuestionType, asked_so_far: Sequence[str]
    ) -> str:
        payload = self._ask(
            system=prompts.QUESTION_SYSTEM_PROMPT,
            user=prompts.question_prompt(question_type, list(asked_so_far)),
            schema=_QUESTION_SCHEMA,
        )
        return payload["question"].strip()

    def _ask(self, *, system: str, user: str, schema: dict) -> dict:
        try:
            message = self._client.messages.create(
                model=self._model,
                max_tokens=_MAX_TOKENS,
                system=system,
                thinking={"type": "adaptive"},
                output_config={
                    "effort": self._effort,
                    "format": {"type": "json_schema", "schema": schema},
                },
                messages=[{"role": "user", "content": user}],
            )
        except anthropic.APIError as error:
            # Re-raised as a domain error *here*, before any provider response
            # detail can reach a log line or an HTTP body (architecture.md §6).
            logger.warning("Model provider call failed: %s", type(error).__name__)
            raise ProviderUnavailableError(
                "Cannot reach the model provider. Check your connection and try again."
            ) from None

        return self._payload(message)

    @staticmethod
    def _payload(message: "anthropic.types.Message") -> dict:
        text = next((block.text for block in message.content if block.type == "text"), "")
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            logger.warning("Model returned a response that was not valid JSON.")
            raise ProviderUnavailableError(
                "The model provider returned an unusable response. Try again."
            ) from None
        if not isinstance(payload, dict):
            raise ProviderUnavailableError(
                "The model provider returned an unusable response. Try again."
            )
        return payload
