import pytest
from pydantic import ValidationError

from app.schemas.credit import ApplicantCreate, SimulationRequest


@pytest.mark.parametrize("vehicle_value", [0, 499999, -1])
def test_rejects_vehicle_below_minimum(vehicle_value: int) -> None:
    with pytest.raises(ValidationError):
        SimulationRequest(
            vehicle_type="electric_bicycle",
            vehicle_value=vehicle_value,
            down_payment=0,
            term_months=12,
        )


def test_rejects_down_payment_above_vehicle_value() -> None:
    with pytest.raises(ValidationError, match="cuota inicial"):
        SimulationRequest(
            vehicle_type="electric_motorcycle",
            vehicle_value=500000,
            down_payment=500001,
            term_months=12,
        )


@pytest.mark.parametrize("phone", ["300 123", "+57300123", "abc123"])
def test_rejects_non_numeric_phone(phone: str) -> None:
    with pytest.raises(ValidationError):
        ApplicantCreate(
            first_name="Ada",
            last_name="Lovelace",
            email="ada@example.com",
            phone=phone,
            city="Bogotá",
        )

