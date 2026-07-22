"""Pure rules about answer attempts, with no I/O of any kind."""

from collections.abc import Iterable

from app.domain.models import Answer

MAX_DESCRIPTION_LENGTH = 2000


def in_attempt_order(answers: Iterable[Answer]) -> tuple[Answer, ...]:
    """Order attempts oldest → newest, breaking ties by insertion order."""
    return tuple(sorted(answers, key=lambda answer: (answer.created_at, answer.id)))


def clean_text(text: str, *, what: str) -> str:
    """Normalize user-entered text, rejecting what would be stored as blank."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError(f"{what} cannot be blank.")
    if len(cleaned) > MAX_DESCRIPTION_LENGTH:
        raise ValueError(f"{what} cannot be longer than {MAX_DESCRIPTION_LENGTH} characters.")
    return cleaned
