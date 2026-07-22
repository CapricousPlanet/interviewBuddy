"""Checks the HTTP surface against contracts/openapi.yaml and specs/frontend.md."""

import pytest
from fastapi.testclient import TestClient

from app.adapters.llm.stub_provider import StubProvider
from app.adapters.persistence.in_memory_repository import InMemoryAnswerRepository
from app.domain.errors import ProviderUnavailableError
from app.domain.models import Feedback
from app.main import create_app

FEEDBACK_BODY = {"strengths": "Concrete.", "improvements": "Quantify it."}


class UnreachableProvider:
    """Stands in for a provider that cannot be reached."""

    def generate_feedback(self, question, answer_text):
        raise ProviderUnavailableError(
            "Cannot reach the model provider. Check your connection and try again."
        )

    def generate_question(self, question_type, asked_so_far):
        raise ProviderUnavailableError("Cannot reach the model provider.")


@pytest.fixture
def client():
    app = create_app(
        InMemoryAnswerRepository(), StubProvider(), ["http://localhost:5173"]
    )
    return TestClient(app)


def _create(client, group="behavioral", description="Tell me about a conflict."):
    response = client.post(f"/groups/{group}/questions", json={"description": description})
    assert response.status_code == 201, response.text
    return response.json()


# -- Groups -----------------------------------------------------------------


def test_groups_view_shows_exactly_two_groups_with_correct_question_counts(client):
    _create(client, "behavioral")
    _create(client, "behavioral", "Describe a project that slipped.")
    _create(client, "system_design", "Design a URL shortener.")

    groups = client.get("/groups").json()

    assert [group["name"] for group in groups] == ["behavioral", "system_design"]
    assert [group["question_count"] for group in groups] == [2, 1]


def test_an_unknown_group_is_a_not_found_error(client):
    response = client.get("/groups/algorithms/questions")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


# -- Question CRUD ----------------------------------------------------------


def test_a_created_question_appears_in_the_list_with_zero_attempts(client):
    created = _create(client)

    listed = client.get("/groups/behavioral/questions").json()

    assert created["attempt_count"] == 0
    assert [question["id"] for question in listed] == [created["id"]]
    assert listed[0]["group"] == "behavioral"


def test_creating_a_blank_question_is_rejected(client):
    response = client.post("/groups/behavioral/questions", json={"description": "   "})

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"


def test_editing_a_question_changes_its_text_and_nothing_else(client):
    created = _create(client)

    updated = client.patch(
        f"/questions/{created['id']}", json={"description": "Edited text."}
    ).json()

    assert updated["description"] == "Edited text."
    assert updated["group"] == created["group"]
    assert updated["created_at"] == created["created_at"]


def test_deleting_a_question_removes_it_and_404s_a_stale_review_link(client):
    created = _create(client)
    client.post(
        f"/questions/{created['id']}/answers",
        json={"transcript": "An answer.", "feedback": FEEDBACK_BODY},
    )

    deleted = client.delete(f"/questions/{created['id']}")

    assert deleted.status_code == 204
    assert client.get("/groups/behavioral/questions").json() == []
    assert client.get(f"/questions/{created['id']}").status_code == 404


def test_operating_on_a_missing_question_is_a_not_found_error(client):
    assert client.get("/questions/4242").status_code == 404
    assert client.patch("/questions/4242", json={"description": "x"}).status_code == 404
    assert client.delete("/questions/4242").status_code == 404


# -- Feedback and attempts --------------------------------------------------


def test_requesting_feedback_writes_nothing(client):
    created = _create(client)

    feedback = client.post(
        f"/questions/{created['id']}/feedback", json={"transcript": "An answer."}
    )

    assert feedback.status_code == 200
    assert set(feedback.json()) == {"strengths", "improvements"}
    # Declining to save leaves no row behind (specs/frontend.md).
    assert client.get(f"/questions/{created['id']}").json()["attempts"] == []


def test_feedback_on_a_blank_transcript_is_rejected(client):
    created = _create(client)

    response = client.post(f"/questions/{created['id']}/feedback", json={"transcript": "   "})

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"


def test_typed_and_spoken_answers_take_the_same_submit_path(client):
    created = _create(client)

    spoken = client.post(
        f"/questions/{created['id']}/feedback",
        json={"transcript": "i disagreed in review and then i instrumented broker time"},
    )
    typed = client.post(
        f"/questions/{created['id']}/feedback",
        json={"transcript": "I disagreed in review, then instrumented broker time."},
    )

    # The backend cannot tell the difference — by design (ADR-0001).
    assert spoken.status_code == typed.status_code == 200


def test_saving_an_attempt_makes_it_appear_in_review_after_all_prior_attempts(client):
    created = _create(client)

    first = client.post(
        f"/questions/{created['id']}/answers",
        json={"transcript": "First try.", "feedback": FEEDBACK_BODY},
    )
    client.post(
        f"/questions/{created['id']}/answers",
        json={"transcript": "Second try.", "feedback": FEEDBACK_BODY},
    )

    detail = client.get(f"/questions/{created['id']}").json()

    assert first.status_code == 201
    assert detail["attempt_count"] == 2
    assert [attempt["transcript"] for attempt in detail["attempts"]] == [
        "First try.",
        "Second try.",
    ]
    assert detail["attempts"][0]["feedback"] == FEEDBACK_BODY


def test_an_attempt_cannot_be_saved_without_feedback(client):
    created = _create(client)

    response = client.post(
        f"/questions/{created['id']}/answers", json={"transcript": "An answer."}
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"


def test_the_review_list_reflects_the_saved_attempt_count(client):
    created = _create(client)
    client.post(
        f"/questions/{created['id']}/answers",
        json={"transcript": "An answer.", "feedback": FEEDBACK_BODY},
    )

    listed = client.get("/groups/behavioral/questions").json()

    assert listed[0]["attempt_count"] == 1


# -- Provider failure -------------------------------------------------------


def test_an_unreachable_provider_is_a_503_with_no_provider_detail():
    app = create_app(InMemoryAnswerRepository(), UnreachableProvider(), [])
    client = TestClient(app)
    created = _create(client)

    response = client.post(f"/questions/{created['id']}/feedback", json={"transcript": "x"})

    assert response.status_code == 503
    body = response.json()
    assert body["code"] == "provider_unavailable"
    assert body["message"] == (
        "Cannot reach the model provider. Check your connection and try again."
    )


def test_history_is_still_browsable_while_the_provider_is_unreachable():
    repository = InMemoryAnswerRepository()
    app = create_app(repository, UnreachableProvider(), [])
    client = TestClient(app)
    created = _create(client)
    client.post(
        f"/questions/{created['id']}/answers",
        json={"transcript": "An answer.", "feedback": FEEDBACK_BODY},
    )

    # Groups / Questions / Review never touch the network (architecture.md §7).
    assert client.get("/groups").status_code == 200
    assert client.get("/groups/behavioral/questions").status_code == 200
    assert len(client.get(f"/questions/{created['id']}").json()["attempts"]) == 1


# -- Secret hygiene ---------------------------------------------------------


def test_no_response_body_carries_an_api_key(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "sk-REDACTED-EXAMPLE")
    created = _create(client)
    client.post(
        f"/questions/{created['id']}/answers",
        json={"transcript": "An answer.", "feedback": FEEDBACK_BODY},
    )

    bodies = [
        client.get("/groups").text,
        client.get("/groups/behavioral/questions").text,
        client.get(f"/questions/{created['id']}").text,
        client.post(f"/questions/{created['id']}/feedback", json={"transcript": "x"}).text,
        client.get("/questions/4242").text,
    ]

    assert all("sk-REDACTED-EXAMPLE" not in body for body in bodies)
