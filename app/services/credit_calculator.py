from decimal import ROUND_HALF_UP, Decimal

from app.schemas.credit import PaymentItem, SimulationRequest, SimulationResponse

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


class CreditCalculator:
    """Pure domain service implementing a fixed-rate French amortization schedule."""

    def __init__(self, monthly_interest_rate: Decimal) -> None:
        self.monthly_interest_rate = monthly_interest_rate

    def simulate(self, request: SimulationRequest) -> SimulationResponse:
        principal = money(request.vehicle_value - request.down_payment)
        if principal == 0:
            return SimulationResponse(
                **request.model_dump(),
                monthly_interest_rate=self.monthly_interest_rate,
                financed_amount=principal,
                monthly_payment=Decimal("0.00"),
                total_interest=Decimal("0.00"),
                total_payment=Decimal("0.00"),
                payment_plan=[],
            )

        regular_payment = self._monthly_payment(principal, request.term_months)
        schedule = self.build_schedule(principal, request.term_months, regular_payment)
        total_payment = money(sum((item.payment for item in schedule), Decimal("0")))
        total_interest = money(total_payment - principal)

        return SimulationResponse(
            **request.model_dump(),
            monthly_interest_rate=self.monthly_interest_rate,
            financed_amount=principal,
            monthly_payment=regular_payment,
            total_interest=total_interest,
            total_payment=total_payment,
            payment_plan=schedule,
        )

    def _monthly_payment(self, principal: Decimal, months: int) -> Decimal:
        rate = self.monthly_interest_rate
        if rate == 0:
            return money(principal / months)
        factor = (Decimal("1") + rate) ** months
        return money(principal * rate * factor / (factor - Decimal("1")))

    def build_schedule(
        self, principal: Decimal, months: int, regular_payment: Decimal
    ) -> list[PaymentItem]:
        """Amortization schedule for an already known principal and installment."""
        if principal <= 0:
            return []

        balance = principal
        schedule: list[PaymentItem] = []
        for installment in range(1, months + 1):
            interest = money(balance * self.monthly_interest_rate)
            principal_payment = money(regular_payment - interest)
            payment = regular_payment

            if installment == months or principal_payment > balance:
                principal_payment = balance
                payment = money(principal_payment + interest)

            balance = money(balance - principal_payment)
            schedule.append(
                PaymentItem(
                    installment_number=installment,
                    payment=payment,
                    interest=interest,
                    principal=principal_payment,
                    remaining_balance=balance,
                )
            )
        return schedule

