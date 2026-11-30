"""Pérdida económica en una moneda; descuento ACT/365 fijo al día de default."""
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class ResultadoLGD:
    vp_neto_al_default: Decimal
    perdida_a_corte: Decimal
    lgd_final: Decimal | None


def calcular_lgd(
    ead: Decimal,
    fecha_default: date,
    fecha_corte: date,
    tasa_efectiva_anual: Decimal,
    flujos: Iterable[tuple[date, Decimal, Decimal]],
    *,
    cerrado: bool,
) -> ResultadoLGD:
    """Cada flujo indica fecha, cobro bruto y costo. Cierre según estado al corte."""
    if not ead.is_finite() or ead <= 0:
        raise ValueError("La LGD requiere EAD positiva.")
    if fecha_corte < fecha_default or not tasa_efectiva_anual.is_finite() or tasa_efectiva_anual <= -1:
        raise ValueError("Revisar corte y tasa efectiva anual.")
    vp = Decimal(0)
    for fecha, cobro, costo in flujos:
        if fecha < fecha_default or any(not v.is_finite() or v < 0 for v in (cobro, costo)):
            raise ValueError("Revisar fecha e importes del flujo de recuperación.")
        if fecha <= fecha_corte:
            tiempo = Decimal((fecha - fecha_default).days) / 365
            vp += (cobro - costo) / (1 + tasa_efectiva_anual) ** tiempo
    perdida = ead - vp
    return ResultadoLGD(vp, perdida, perdida / ead if cerrado else None)
