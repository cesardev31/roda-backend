import httpx
import pytest

from app.main import app


@pytest.mark.asyncio
async def test_simulation_endpoint() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/simulations",
            json={
                "vehicle_type": "electric_bicycle",
                "vehicle_value": 3000000,
                "down_payment": 500000,
                "term_months": 12,
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["financed_amount"] == "2500000.00"
    assert len(body["payment_plan"]) == 12


@pytest.mark.asyncio
async def test_simulation_endpoint_returns_validation_details() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/simulations",
            json={
                "vehicle_type": "electric_bicycle",
                "vehicle_value": 100,
                "down_payment": 0,
                "term_months": 12,
            },
        )

    assert response.status_code == 422
    assert response.json()["detail"]
