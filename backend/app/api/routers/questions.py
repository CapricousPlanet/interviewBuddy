"""HTTP routes for question CRUD and attempt history."""

from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import catalog_service
from app.api.schemas import QuestionDetail, QuestionInput, QuestionSummary
from app.domain.models import QuestionType
from app.services.catalog_service import CatalogService

router = APIRouter(tags=["questions"])


@router.get(
    "/groups/{group}/questions",
    response_model=list[QuestionSummary],
    operation_id="listQuestions",
)
def list_questions(
    group: str, service: CatalogService = Depends(catalog_service)
) -> list[QuestionSummary]:
    questions = service.list_questions(QuestionType.from_name(group))
    return [QuestionSummary.of(question) for question in questions]


@router.post(
    "/groups/{group}/questions",
    response_model=QuestionSummary,
    status_code=status.HTTP_201_CREATED,
    operation_id="createQuestion",
)
def create_question(
    group: str,
    body: QuestionInput,
    service: CatalogService = Depends(catalog_service),
) -> QuestionSummary:
    created = service.create_question(QuestionType.from_name(group), body.description)
    return QuestionSummary.of(created)


@router.get(
    "/questions/{question_id}",
    response_model=QuestionDetail,
    operation_id="getQuestion",
)
def get_question(
    question_id: int, service: CatalogService = Depends(catalog_service)
) -> QuestionDetail:
    return QuestionDetail.of(service.get_question(question_id))


@router.patch(
    "/questions/{question_id}",
    response_model=QuestionSummary,
    operation_id="updateQuestion",
)
def update_question(
    question_id: int,
    body: QuestionInput,
    service: CatalogService = Depends(catalog_service),
) -> QuestionSummary:
    return QuestionSummary.of(service.update_question(question_id, body.description))


@router.delete(
    "/questions/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="deleteQuestion",
)
def delete_question(
    question_id: int, service: CatalogService = Depends(catalog_service)
) -> Response:
    service.delete_question(question_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
