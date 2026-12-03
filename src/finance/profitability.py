"""Rentabilidad de un crédito sintético a un año. Importes devengados en USD."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Profitability:
    """Importes en USD. Los costos, la pérdida y el impuesto se expresan en positivo."""

    margin_before_risk: Decimal
    expected_loss: Decimal
    profit_before_tax: Decimal
    tax: Decimal
    profit_after_tax: Decimal


def annual_profitability(
    *,
    gross_income: Decimal,
    funding_cost: Decimal,
    operating_cost: Decimal,
    expected_loss: Decimal,
    tax_rate: Decimal,
) -> Profitability:
    """Calcula el margen de un año antes y después de riesgo e impuestos.

    El ingreso bruto incluye intereses y comisiones devengados en el período,
    antes de cualquier reducción por incumplimiento. El fondeo y la operación
    corresponden al mismo crédito y año. La pérdida esperada se recibe en USD
    para ese horizonte, neta de recuperaciones. Los flujos ya ajustados por
    default requieren una conciliación previa para reconstruir el ingreso bruto.

    La tasa impositiva es una fracción entre 0 y 1. El escenario aplica un
    impuesto proporcional a la utilidad positiva, sin crédito por quebrantos.
    Se conserva la precisión decimal del cálculo hasta su presentación.
    """
    inputs = {
        "gross_income": gross_income,
        "funding_cost": funding_cost,
        "operating_cost": operating_cost,
        "expected_loss": expected_loss,
        "tax_rate": tax_rate,
    }
    for name, value in inputs.items():
        if not isinstance(value, Decimal):
            raise TypeError(f"{name} requiere Decimal")
        if not value.is_finite() or value < 0:
            raise ValueError(f"{name} debe ser finito y no negativo")
    if tax_rate > 1:
        raise ValueError("tax_rate debe ser una fracción entre 0 y 1")

    margin = gross_income - funding_cost - operating_cost
    profit = margin - expected_loss
    tax = max(profit, Decimal(0)) * tax_rate
    return Profitability(margin, expected_loss, profit, tax, profit - tax)
