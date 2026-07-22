"""Wire types, mirroring contracts/openapi.yaml one-to-one."""

# contracts/openapi.yaml is the source of truth. These are hand-maintained to
# match it; if a shape here disagrees with the contract, the contract wins and
# this file is the bug (CLAUDE.md, "API contract").

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.domain.models import Answer as AnswerEntity
from app.domain.models import Feedback as FeedbackEntity
from app.domain.models import Question as QuestionEntity
from app.domain.models import QuestionGroup as QuestionGroupEntity

GroupName = Literal["behavioral", "system_design"]
ErrorCode = Literal["not_found", "invalid_request", "provider_unavailable"]


class Group(BaseModel):
    id: int
    name: GroupName
    question_count: int = Field(ge=0)

    @classmethod
    def of(cls, group: QuestionGroupEntity) -> "Group":
        return cls(id=group.id, name=group.name.value, question_count=group.question_count)


class QuestionInput(BaseModel):
    description: str = Field(min_length=1, max_length=2000)


class Feedback(BaseModel):
    strengths: str
    improvements: str

    @classmethod
    def of(cls, feedback: FeedbackEntity) -> "Feedback":
        return cls(strengths=feedback.strengths, improvements=feedback.improvements)

    def to_domain(self) -> FeedbackEntity:
        return FeedbackEntity(strengths=self.strengths, improvements=self.improvements)


class Answer(BaseModel):
    id: int
    question_id: int
    transcript: str
    feedback: Feedback
    created_at: datetime

    @classmethod
    def of(cls, answer: AnswerEntity) -> "Answer":
        return cls(
            id=answer.id,
            question_id=answer.question_id,
            transcript=answer.transcript,
            feedback=Feedback.of(answer.feedback),
            created_at=answer.created_at,
        )


class QuestionSummary(BaseModel):
    id: int
    group: GroupName
    description: str
    created_at: datetime
    attempt_count: int = Field(ge=0)

    @classmethod
    def of(cls, question: QuestionEntity) -> "QuestionSummary":
        return cls(
            id=question.id,
            group=question.group.value,
            description=question.description,
            created_at=question.created_at,
            attempt_count=question.attempt_count,
        )


class QuestionDetail(QuestionSummary):
    attempts: list[Answer]

    @classmethod
    def of(cls, question: QuestionEntity) -> "QuestionDetail":
        return cls(
            **QuestionSummary.of(question).model_dump(),
            attempts=[Answer.of(attempt) for attempt in question.attempts],
        )


class FeedbackRequest(BaseModel):
    transcript: str = Field(min_length=1)


class AnswerInput(BaseModel):
    transcript: str = Field(min_length=1)
    feedback: Feedback


class Error(BaseModel):
    code: ErrorCode
    message: str
