"""Checks the services against their specs, with no database and no network."""

import pytest

from app.adapters.llm.stub_provider import StubProvider
from app.adapters.persistence.in_memory_repository import InMemoryAnswerRepository
from app.domain.errors import InvalidRequestError, NotFoundError
from app.domain.models import QuestionType
from app.services.catalog_service import CatalogService
from app.services.feedback_service import FeedbackService
from app.services.question_service import QuestionService


@pytest.fixture
def repository():
    return InMemoryAnswerRepository()


def test_catalog_trims_surrounding_whitespace_from_a_question(repository):
    service = CatalogService(repository)

    created = service.create_question(QuestionType.BEHAVIORAL, "  Tell me about a conflict.  ")

    assert created.description == "Tell me about a conflict."


def test_catalog_rejects_a_question_longer_than_the_contract_allows(repository):
    service = CatalogService(repository)

    with pytest.raises(InvalidRequestError):
        service.create_question(QuestionType.BEHAVIORAL, "x" * 2001)


def test_feedback_service_persists_nothing(repository):
    catalog = CatalogService(repository)
    question = catalog.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    service = FeedbackService(repository, StubProvider())

    service.feedback_for(question.id, "An answer.")

    assert catalog.get_question(question.id).attempts == ()


def test_feedback_on_a_missing_question_is_not_found(repository):
    service = FeedbackService(repository, StubProvider())

    with pytest.raises(NotFoundError):
        service.feedback_for(4242, "An answer.")


def test_question_service_passes_the_pool_the_provider_must_not_repeat(repository):
    catalog = CatalogService(repository)
    catalog.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    seen: list[list[str]] = []

    class RecordingProvider(StubProvider):
        def generate_question(self, question_type, asked_so_far):
            seen.append(list(asked_so_far))
            return "A new question."

    service = QuestionService(repository, RecordingProvider())

    assert service.next_question(QuestionType.BEHAVIORAL) == "A new question."
    assert seen == [["Tell me about a conflict."]]
