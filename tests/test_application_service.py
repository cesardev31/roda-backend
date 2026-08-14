import uuid
from datetime import UTC, datetime
from decimal import Decimal

from app.db.models import CreditApplication
from app.services.applications import ApplicationService


def make_record(**overrides) -> CreditApplication:
    values = {
        "id": uuid.uuid4(),
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada@example.com",
        "phone": "3001234567",
        "city": "Bogotá",
        "vehicle_type": "electric_motorcycle",
        "vehicle_value": Decimal("8000000.00"),
        "down_payment": Decimal("1000000.00"),
        "term_months": 24,
        "monthly_interest_rate": Decimal("0.015"),
        "financed_amount": Decimal("7000000.00"),
        "monthly_payment": Decimal("349468.71"),
        "total_interest": Decimal("1387249.15"),
        "total_payment": Decimal("8387249.15"),
        "created_at": datetime.now(UTC),
    }
    values.update(overrides)
    return CreditApplication(**values)


def test_response_mirrors_the_persisted_figures() -> None:
    record = make_record()

    simulation = ApplicationService.to_response(record).simulation

    assert simulation.financed_amount == record.financed_amount
    assert simulation.monthly_payment == record.monthly_payment
    assert simulation.total_interest == record.total_interest
    assert simulation.total_payment == record.total_payment
    assert simulation.monthly_interest_rate == record.monthly_interest_rate


def test_schedule_is_consistent_with_the_persisted_figures() -> None:
    record = make_record()

    plan = ApplicationService.to_response(record).simulation.payment_plan

    assert len(plan) == record.term_months
    assert plan[-1].remaining_balance == Decimal("0.00")
    assert sum(item.principal for item in plan) == record.financed_amount
    assert sum(item.payment for item in plan) == record.total_payment


def test_application_without_financing_has_no_schedule() -> None:
    record = make_record(
        down_payment=Decimal("8000000.00"),
        financed_amount=Decimal("0.00"),
        monthly_payment=Decimal("0.00"),
        total_interest=Decimal("0.00"),
        total_payment=Decimal("0.00"),
    )

    assert ApplicationService.to_response(record).simulation.payment_plan == []
