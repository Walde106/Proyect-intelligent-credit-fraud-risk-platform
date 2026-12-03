"""Precio mínimo para un crédito en USD con un único pago al año."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from .profitability import annual_profitability
from .raroc import RarocResult, annual_raroc

BASIS_POINT = Decimal("0.0001")


@dataclass(frozen=True)
class AnnualQuote:
    annual_interest_rate: Decimal
    assessment: RarocResult


def minimum_annual_rate(
    *,
    principal: Decimal,
    fee_income: Decimal,
    funding_cost: Decimal,
    operating_cost: Decimal,
    expected_loss: Decimal,
    tax_rate: Decimal,
    economic_capital: Decimal,
    tax_basis: Literal["before_tax", "after_tax"],
    hurdle_rate: Decimal,
    capital_share: Decimal = Decimal("1"),
) -> AnnualQuote:
    """Busca la primera tasa no negativa, en puntos básicos enteros, que cumple.

    El banco desembolsa el principal íntegro y cobra intereses sobre ese saldo
    por un año. Capital, intereses y comisión fija se pagan al vencimiento.
    La comisión en USD es ingreso adicional al interés. El precio devuelto es
    la tasa de interés del período anual, sin incorporar la comisión en la tasa.
    La demanda, la exposición, los costos, la pérdida esperada y el capital se
    mantienen constantes al variar el precio. Los módulos de rentabilidad y
    RAROC aplican las convenciones de impuestos y asignación de capital.
    """
    if not isinstance(principal, Decimal) or not isinstance(fee_income, Decimal):
        raise TypeError("principal y fee_income requieren Decimal")
    if not principal.is_finite() or principal <= 0:
        raise ValueError("El principal debe ser finito y positivo")
    if not fee_income.is_finite() or fee_income < 0:
        raise ValueError("La comisión debe ser finita y no negativa")

    def quote(basis_points: int) -> AnnualQuote:
        rate = BASIS_POINT * basis_points
        profit = annual_profitability(
            gross_income=principal * rate + fee_income,
            funding_cost=funding_cost,
            operating_cost=operating_cost,
            expected_loss=expected_loss,
            tax_rate=tax_rate,
        )
        assessment = annual_raroc(
            profit,
            economic_capital=economic_capital,
            capital_share=capital_share,
            tax_basis=tax_basis,
            hurdle_rate=hurdle_rate,
        )
        return AnnualQuote(rate, assessment)

    zero_quote = quote(0)
    if zero_quote.assessment.meets_hurdle:
        return zero_quote
    if tax_basis == "after_tax" and tax_rate == 1 and hurdle_rate > 0:
        raise ValueError("Con impuesto del 100 %, el retorno neto positivo es inalcanzable")

    # El beneficio crece con el precio bajo los supuestos del crédito.
    # Se acota la solución y se busca el primer punto básico que cumple.
    lower, upper = 0, 10_000
    while not quote(upper).assessment.meets_hurdle:
        lower, upper = upper, upper * 2
    while upper - lower > 1:
        middle = (lower + upper) // 2
        if quote(middle).assessment.meets_hurdle:
            upper = middle
        else:
            lower = middle
    return quote(upper)
