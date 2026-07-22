"""HTTP routes for the two fixed question categories."""

from fastapi import APIRouter, Depends

from app.api.dependencies import catalog_service
from app.api.schemas import Group
from app.services.catalog_service import CatalogService

router = APIRouter(tags=["groups"])


@router.get("/groups", response_model=list[Group], operation_id="listGroups")
def list_groups(service: CatalogService = Depends(catalog_service)) -> list[Group]:
    return [Group.of(group) for group in service.list_groups()]
