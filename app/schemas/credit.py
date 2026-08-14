from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

Money = Annotated[Decimal, Field(max_digits=14, decimal_places=2)]
RequiredText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class VehicleType(StrEnum):
    ELECTRIC_BICYCLE = "electric_bicycle"
    ELECTRIC_MOTORCYCLE = "electric_motorcycle"


class SimulationRequest(BaseModel):
    vehicle_type: VehicleType
    vehicle_value: Money = Field(ge=Decimal("500000"))
    down_payment: Money = Field(ge=0)
    term_months: int = Field(ge=1, le=60)

    @model_validator(mode="after")
    def validate_down_payment(self) -> "SimulationRequest":
        if self.down_payment > self.vehicle_value:
            raise ValueError("La cuota inicial no puede superar el valor del vehículo")
        return self


class PaymentItem(BaseModel):
    installment_number: int
    payment: Money
    interest: Money
    principal: Money
    remaining_balance: Money


class SimulationResponse(BaseModel):
    vehicle_type: VehicleType
    vehicle_value: Money
    down_payment: Money
    term_months: int
    monthly_interest_rate: Decimal
    financed_amount: Money
    monthly_payment: Money
    total_interest: Money
    total_payment: Money
    payment_plan: list[PaymentItem]


class ApplicantCreate(BaseModel):
    first_name: RequiredText
    last_name: RequiredText
    email: EmailStr
    phone: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, pattern=r"^[0-9]+$", min_length=7, max_length=15
        ),
    ]
    city: RequiredText


class ApplicationCreate(BaseModel):
    applicant: ApplicantCreate
    simulation: SimulationRequest


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    applicant: ApplicantCreate
    simulation: SimulationResponse
    created_at: datetime
