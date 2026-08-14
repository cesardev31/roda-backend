from app.db.models import CreditApplication
from app.repositories.applications import ApplicationRepository
from app.schemas.credit import (
    ApplicantCreate,
    ApplicationCreate,
    ApplicationResponse,
    SimulationRequest,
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

    def to_response(self, record: CreditApplication) -> ApplicationResponse:
        request = SimulationRequest(
            vehicle_type=record.vehicle_type,
            vehicle_value=record.vehicle_value,
            down_payment=record.down_payment,
            term_months=record.term_months,
        )
        # Rebuild with the persisted rate so old applications remain stable after config changes.
        simulation = CreditCalculator(record.monthly_interest_rate).simulate(request)
        simulation.financed_amount = record.financed_amount
        simulation.monthly_payment = record.monthly_payment
        simulation.total_interest = record.total_interest
        simulation.total_payment = record.total_payment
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
