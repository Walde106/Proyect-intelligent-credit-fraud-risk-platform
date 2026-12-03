"""RAROC de un crédito en USD sobre un horizonte anual."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from .profitability import Profitability


@dataclass(frozen=True)
class RarocResult:
    tax_basis: Literal["before_tax", "after_tax"]
    adjusted_profit: Decimal
    allocated_capital: Decimal
    raroc: Decimal
    hurdle_rate: Decimal
    meets_hurdle: bool


def annual_raroc(
    profitability: Profitability,
    *,
    economic_capital: Decimal,
    capital_share: Decimal = Decimal("1"),
    tax_basis: Literal["before_tax", "after_tax"],
    hurdle_rate: Decimal,
) -> RarocResult:
    """Compara el retorno anual con un objetivo anual en la base fiscal elegida.

    El beneficio corresponde a la operación. Si el capital ya está asignado,
    capital_share vale 1. Si se parte de capital común, se aplica la cuota
    acordada para la operación. Las cuotas de un reparto completo suman 1.
    Se supone que el capital asignado permanece constante durante el año.
    Las tasas se expresan como fracciones. La igualdad con el objetivo cumple.
    """
    for name, value in (
        ("economic_capital", economic_capital),
        ("capital_share", capital_share),
        ("hurdle_rate", hurdle_rate),
    ):
        if not isinstance(value, Decimal):
            raise TypeError(f"{name} requiere Decimal")
        if not value.is_finite():
            raise ValueError(f"{name} debe ser finito")
    if economic_capital <= 0:
        raise ValueError("El RAROC requiere capital económico positivo")
    if not 0 < capital_share <= 1:
        raise ValueError("La cuota de capital debe ser mayor que cero y como máximo 1")

    if tax_basis == "before_tax":
        profit = profitability.profit_before_tax
    elif tax_basis == "after_tax":
        profit = profitability.profit_after_tax
    else:
        raise ValueError("tax_basis debe ser before_tax o after_tax")

    capital = economic_capital * capital_share
    return RarocResult(
        tax_basis=tax_basis,
        adjusted_profit=profit,
        allocated_capital=capital,
        raroc=profit / capital,
        hurdle_rate=hurdle_rate,
        meets_hurdle=profit >= hurdle_rate * capital,
    )
