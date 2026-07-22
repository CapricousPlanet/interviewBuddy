"""Resolves the services a router needs from the running application."""

# Routers depend on services; main.py is still the only module that knows which
# adapter implements which port. These functions are the seam between the two.

from fastapi import Request

from app.services.catalog_service import CatalogService
from app.services.feedback_service import FeedbackService


def catalog_service(request: Request) -> CatalogService:
    return request.app.state.catalog_service


def feedback_service(request: Request) -> FeedbackService:
    return request.app.state.feedback_service
