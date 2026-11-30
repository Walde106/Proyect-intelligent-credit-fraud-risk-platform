"""EAD de principal para el caso sintético de un único desembolso."""
from collections.abc import Iterable
from datetime import date
from decimal import Decimal


def ead_principal(
    desembolso: Decimal,
    fecha_desembolso: date,
    fecha_default: date,
    amortizaciones: Iterable[tuple[date, Decimal]],
) -> Decimal:
    """Saldo al inicio del día de default. Cada pago corresponde solo a principal."""
    if fecha_default < fecha_desembolso or not desembolso.is_finite() or desembolso <= 0:
        raise ValueError("Revisar desembolso y fechas.")
    amortizado = Decimal(0)
    for fecha, principal in amortizaciones:
        if fecha < fecha_desembolso or not principal.is_finite() or principal < 0:
            raise ValueError("Amortización inválida.")
        if fecha < fecha_default:
            amortizado += principal
    if amortizado > desembolso:
        raise ValueError("El principal amortizado antes del default supera el desembolso.")
    return desembolso - amortizado
