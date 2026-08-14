from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_calculator
from app.schemas.credit import SimulationRequest, SimulationResponse
from app.services.credit_calculator import CreditCalculator

router = APIRouter(prefix="/simulations", tags=["simulations"])


@router.post("", response_model=SimulationResponse)
async def simulate_credit(
    payload: SimulationRequest,
    calculator: Annotated[CreditCalculator, Depends(get_calculator)],
) -> SimulationResponse:
    return calculator.simulate(payload)
