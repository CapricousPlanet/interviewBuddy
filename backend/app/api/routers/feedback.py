"""HTTP route for evaluating a transcript without saving anything."""

from fastapi import APIRouter, Depends

from app.api.schemas import Feedback, FeedbackRequest
from app.api.dependencies import feedback_service
from app.services.feedback_service import FeedbackService

router = APIRouter(tags=["feedback"])


@router.post(
    "/questions/{question_id}/feedback",
    response_model=Feedback,
    operation_id="requestFeedback",
)
def request_feedback(
    question_id: int,
    body: FeedbackRequest,
    service: FeedbackService = Depends(feedback_service),
) -> Feedback:
    # Persists nothing: the user decides afterwards whether to keep the attempt,
    # and only then does the client POST to /questions/{id}/answers. Splitting
    # the two steps is what makes "discard" leave no trace (specs/frontend.md).
    return Feedback.of(service.feedback_for(question_id, body.transcript))
