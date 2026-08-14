from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_session
from app.repositories.applications import ApplicationRepository
from app.services.applications import ApplicationService
from app.services.credit_calculator import CreditCalculator


async def get_calculator() -> CreditCalculator:
    return CreditCalculator(get_settings().monthly_interest_rate)


async def get_application_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    calculator: Annotated[CreditCalculator, Depends(get_calculator)],
) -> ApplicationService:
    return ApplicationService(ApplicationRepository(session), calculator)
