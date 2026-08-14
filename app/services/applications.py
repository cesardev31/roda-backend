from app.db.models import CreditApplication
from app.repositories.applications import ApplicationRepository
from app.schemas.credit import (
    ApplicantCreate,
    ApplicationCreate,
    ApplicationResponse,
    SimulationResponse,
    VehicleType,
)
from app.services.credit_calculator import CreditCalculator


class ApplicationService:
    def __init__(
        self, repository: ApplicationRepository, calculator: CreditCalculator
    ) -> None:
        self.repository = repository
        self.calculator = calculator

    async def create(self, payload: ApplicationCreate) -> ApplicationResponse:
        simulation = self.calculator.simulate(payload.simulation)
        record = await self.repository.create(payload, simulation)
        return self.to_response(record)

    @staticmethod
    def to_response(record: CreditApplication) -> ApplicationResponse:
        # Every figure comes from the row, so the response stays internally consistent
        # even if the rate or the formula changes after the application was created.
        # Only the schedule is derived, from those same persisted numbers.
        simulation = SimulationResponse(
            vehicle_type=VehicleType(record.vehicle_type),
            vehicle_value=record.vehicle_value,
            down_payment=record.down_payment,
            term_months=record.term_months,
            monthly_interest_rate=record.monthly_interest_rate,
            financed_amount=record.financed_amount,
            monthly_payment=record.monthly_payment,
            total_interest=record.total_interest,
            total_payment=record.total_payment,
            payment_plan=CreditCalculator(record.monthly_interest_rate).build_schedule(
                record.financed_amount, record.term_months, record.monthly_payment
            ),
        )
        return ApplicationResponse(
            id=record.id,
            applicant=ApplicantCreate(
                first_name=record.first_name,
                last_name=record.last_name,
                email=record.email,
                phone=record.phone,
                city=record.city,
            ),
            simulation=simulation,
            created_at=record.created_at,
        )
