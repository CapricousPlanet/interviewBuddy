"""One suite every AnswerRepository implementation must pass unchanged."""

# Substitutability is demonstrated by a passing test, not asserted in a
# document (architecture.md §4). Test names are the acceptance criteria in
# specs/data-model.md.

import pytest

from app.adapters.persistence.in_memory_repository import InMemoryAnswerRepository
from app.adapters.persistence.sqlite_repository import SqliteAnswerRepository
from app.domain.errors import NotFoundError
from app.domain.models import Feedback, QuestionType

FEEDBACK = Feedback(strengths="Specific and concrete.", improvements="Quantify the result.")


@pytest.fixture(params=["sqlite", "in_memory"])
def repository(request, tmp_path):
    if request.param == "sqlite":
        return SqliteAnswerRepository(tmp_path / "data" / "interviewbuddy.db")
    return InMemoryAnswerRepository()


def test_lists_exactly_the_two_seeded_groups(repository):
    groups = repository.list_groups()
    assert [group.name for group in groups] == [
        QuestionType.BEHAVIORAL,
        QuestionType.SYSTEM_DESIGN,
    ]
    assert all(group.question_count == 0 for group in groups)


def test_group_question_counts_track_created_questions(repository):
    repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a slip.")
    repository.create_question(QuestionType.SYSTEM_DESIGN, "Design a URL shortener.")

    counts = {group.name: group.question_count for group in repository.list_groups()}
    assert counts == {QuestionType.BEHAVIORAL: 2, QuestionType.SYSTEM_DESIGN: 1}


def test_a_question_can_receive_more_than_one_attempt_and_none_overwrite_prior_ones(
    repository,
):
    question = repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")

    first = repository.add_answer(question.id, "First try.", FEEDBACK)
    second = repository.add_answer(question.id, "Second try.", FEEDBACK)

    stored = repository.get_question(question.id)
    assert first.id != second.id
    assert [attempt.transcript for attempt in stored.attempts] == ["First try.", "Second try."]


def test_attempt_history_is_returned_oldest_to_newest(repository):
    question = repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    for index in range(4):
        repository.add_answer(question.id, f"Attempt {index}.", FEEDBACK)

    attempts = repository.get_question(question.id).attempts
    assert [attempt.transcript for attempt in attempts] == [
        "Attempt 0.",
        "Attempt 1.",
        "Attempt 2.",
        "Attempt 3.",
    ]
    assert list(attempts) == sorted(attempts, key=lambda attempt: attempt.created_at)


def test_an_answer_is_never_stored_without_both_feedback_fields(repository):
    question = repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    repository.add_answer(question.id, "An answer.", FEEDBACK)

    stored = repository.get_question(question.id).attempts[0]
    assert stored.feedback.strengths == FEEDBACK.strengths
    assert stored.feedback.improvements == FEEDBACK.improvements


def test_filtering_questions_by_group_returns_only_that_group(repository):
    repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    repository.create_question(QuestionType.SYSTEM_DESIGN, "Design a URL shortener.")

    behavioral = repository.list_questions(QuestionType.BEHAVIORAL)
    assert [question.description for question in behavioral] == ["Tell me about a conflict."]
    assert len(repository.list_questions()) == 2


def test_listed_questions_carry_their_attempt_count(repository):
    question = repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    repository.add_answer(question.id, "One.", FEEDBACK)
    repository.add_answer(question.id, "Two.", FEEDBACK)

    listed = repository.list_questions(QuestionType.BEHAVIORAL)[0]
    assert listed.attempt_count == 2


def test_update_question_changes_description_and_leaves_group_and_answers_untouched(
    repository,
):
    question = repository.create_question(QuestionType.BEHAVIORAL, "Original text.")
    repository.add_answer(question.id, "An answer.", FEEDBACK)

    updated = repository.update_question(question.id, "Edited text.")

    assert updated.description == "Edited text."
    assert updated.group == QuestionType.BEHAVIORAL
    assert repository.get_question(question.id).attempts[0].transcript == "An answer."


def test_delete_question_removes_the_question_and_all_of_its_answer_rows(repository):
    question = repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    survivor = repository.create_question(QuestionType.BEHAVIORAL, "Another question.")
    repository.add_answer(question.id, "An answer.", FEEDBACK)
    repository.add_answer(survivor.id, "Untouched.", FEEDBACK)

    repository.delete_question(question.id)

    assert repository.get_question(question.id) is None
    assert len(repository.get_question(survivor.id).attempts) == 1


def test_update_on_a_missing_question_fails_rather_than_silently_succeeding(repository):
    with pytest.raises(NotFoundError):
        repository.update_question(4242, "Edited text.")


def test_delete_on_a_missing_question_fails_rather_than_silently_succeeding(repository):
    with pytest.raises(NotFoundError):
        repository.delete_question(4242)


def test_adding_an_answer_to_a_missing_question_fails(repository):
    with pytest.raises(NotFoundError):
        repository.add_answer(4242, "An answer.", FEEDBACK)


def test_get_question_returns_none_for_a_missing_question(repository):
    assert repository.get_question(4242) is None


def test_deleting_the_sqlite_file_removes_all_local_state(tmp_path):
    database_path = tmp_path / "data" / "interviewbuddy.db"
    repository = SqliteAnswerRepository(database_path)
    question = repository.create_question(QuestionType.BEHAVIORAL, "Tell me about a conflict.")
    repository.add_answer(question.id, "An answer.", FEEDBACK)

    database_path.unlink()
    reopened = SqliteAnswerRepository(database_path)

    assert reopened.list_questions() == []
    assert [group.question_count for group in reopened.list_groups()] == [0, 0]
