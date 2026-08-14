from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CreditApplication
from app.schemas.credit import ApplicationCreate, SimulationResponse


class ApplicationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, payload: ApplicationCreate, simulation: SimulationResponse
    ) -> CreditApplication:
        applicant = payload.applicant
        record = CreditApplication(
            first_name=applicant.first_name,
            last_name=applicant.last_name,
            email=str(applicant.email),
            phone=applicant.phone,
            city=applicant.city,
            vehicle_type=simulation.vehicle_type.value,
            vehicle_value=simulation.vehicle_value,
            down_payment=simulation.down_payment,
            term_months=simulation.term_months,
            monthly_interest_rate=simulation.monthly_interest_rate,
            financed_amount=simulation.financed_amount,
            monthly_payment=simulation.monthly_payment,
            total_interest=simulation.total_interest,
            total_payment=simulation.total_payment,
        )
        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def get(self, application_id: UUID) -> CreditApplication | None:
        return await self.session.scalar(
            select(CreditApplication).where(CreditApplication.id == application_id)
        )

