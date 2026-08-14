from decimal import Decimal

from app.schemas.credit import SimulationRequest, VehicleType
from app.services.credit_calculator import CreditCalculator


def make_request(**overrides) -> SimulationRequest:
    values = {
        "vehicle_type": VehicleType.ELECTRIC_BICYCLE,
        "vehicle_value": Decimal("3000000"),
        "down_payment": Decimal("500000"),
        "term_months": 12,
    }
    values.update(overrides)
    return SimulationRequest(**values)


def test_builds_balanced_french_amortization_plan() -> None:
    result = CreditCalculator(Decimal("0.015")).simulate(make_request())

    assert result.financed_amount == Decimal("2500000.00")
    assert len(result.payment_plan) == 12
    assert result.payment_plan[-1].remaining_balance == Decimal("0.00")
    assert sum(item.principal for item in result.payment_plan) == result.financed_amount
    assert sum(item.interest for item in result.payment_plan) == result.total_interest
    assert sum(item.payment for item in result.payment_plan) == result.total_payment


def test_supports_zero_interest() -> None:
    result = CreditCalculator(Decimal("0")).simulate(make_request(term_months=10))

    assert result.monthly_payment == Decimal("250000.00")
    assert result.total_interest == Decimal("0.00")
    assert result.total_payment == Decimal("2500000.00")


def test_full_down_payment_has_no_installments() -> None:
    result = CreditCalculator(Decimal("0.015")).simulate(
        make_request(vehicle_value=Decimal("500000"), down_payment=Decimal("500000"))
    )

    assert result.financed_amount == Decimal("0.00")
    assert result.payment_plan == []

