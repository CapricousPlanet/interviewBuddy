"""HTTP route for saving one attempt at a question."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import catalog_service
from app.api.schemas import Answer, AnswerInput
from app.services.catalog_service import CatalogService

router = APIRouter(tags=["questions"])


@router.post(
    "/questions/{question_id}/answers",
    response_model=Answer,
    status_code=status.HTTP_201_CREATED,
    operation_id="addAnswer",
)
def add_answer(
    question_id: int,
    body: AnswerInput,
    service: CatalogService = Depends(catalog_service),
) -> Answer:
    # Transcript and both feedback fields are written in one call — there is no
    # code path that persists one without the other (specs/data-model.md).
    saved = service.add_answer(question_id, body.transcript, body.feedback.to_domain())
    return Answer.of(saved)
