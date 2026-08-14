from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_application_service
from app.schemas.credit import ApplicationCreate, ApplicationResponse
from app.services.applications import ApplicationService

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
async def create_application(
    payload: ApplicationCreate,
    service: Annotated[ApplicationService, Depends(get_application_service)],
) -> ApplicationResponse:
    return await service.create(payload)


@router.get("/{application_id}", response_model=ApplicationResponse)
async def get_application(
    application_id: UUID,
    service: Annotated[ApplicationService, Depends(get_application_service)],
) -> ApplicationResponse:
    record = await service.repository.get(application_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitud no encontrada")
    return service.to_response(record)
