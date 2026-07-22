"""The entities every other layer is written in terms of."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from app.domain.errors import NotFoundError

QuestionId = int
AnswerId = int
GroupId = int


class QuestionType(str, Enum):
    """The two fixed v1 categories. Mirrors the `question_groups.name` column."""

    BEHAVIORAL = "behavioral"
    SYSTEM_DESIGN = "system_design"

    @classmethod
    def from_name(cls, name: str) -> "QuestionType":
        """Resolve a category name from a URL, or fail as a missing resource."""
        try:
            return cls(name)
        except ValueError:
            raise NotFoundError(f"No question category named {name!r}.") from None


@dataclass(frozen=True)
class Feedback:
    """One evaluation of one answer, as two free-text fields."""

    strengths: str
    improvements: str


@dataclass(frozen=True)
class Answer:
    """One saved attempt at a question, with the feedback it received."""

    id: AnswerId
    question_id: QuestionId
    transcript: str
    feedback: Feedback
    created_at: datetime


@dataclass(frozen=True)
class Question:
    """One interview question, optionally carrying its attempt history."""

    id: QuestionId
    group: QuestionType
    description: str
    created_at: datetime
    attempt_count: int = 0
    # Populated only by `get_question`; list reads leave it empty and rely on
    # `attempt_count` (architecture.md §3 — eager loading, single-user scale).
    attempts: tuple[Answer, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class QuestionGroup:
    """One question category and how many questions it holds."""

    id: GroupId
    name: QuestionType
    question_count: int
