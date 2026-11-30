"""Curva mensual de primer incumplimiento, sin eventos competidores."""

from collections.abc import Iterable
from dataclasses import dataclass
from math import isfinite
from numbers import Real


@dataclass(frozen=True)
class PeriodoPD:
    mes: int
    pd_condicional: float
    supervivencia_inicio: float
    pd_marginal: float
    pd_acumulada: float
    supervivencia_fin: float


def construir_curva_pd(pd_condicionales: Iterable[float]) -> list[PeriodoPD]:
    """Construye una fila por mes a partir de probabilidades entre 0 y 1.

    La primera entrada corresponde al mes 1 posterior al corte. Cada PD
    condicional expresa el riesgo de incumplir en el mes dado que el
    préstamo llegó a su inicio sin incumplir.
    """
    curva = []
    supervivencia = 1.0
    acumulada = 0.0

    for mes, valor in enumerate(pd_condicionales, start=1):
        if isinstance(valor, bool) or not isinstance(valor, Real):
            raise TypeError(f"Mes {mes}: la PD condicional debe ser numérica")
        if not 0 <= valor <= 1 or not isfinite(valor):
            raise ValueError(f"Mes {mes}: la PD debe ser finita y estar entre 0 y 1")

        condicional = float(valor)
        marginal = supervivencia * condicional
        supervivencia_fin = supervivencia * (1.0 - condicional)
        acumulada += marginal

        curva.append(
            PeriodoPD(
                mes=mes,
                pd_condicional=condicional,
                supervivencia_inicio=supervivencia,
                pd_marginal=marginal,
                pd_acumulada=acumulada,
                supervivencia_fin=supervivencia_fin,
            )
        )
        supervivencia = supervivencia_fin

    if not curva:
        raise ValueError("Se requiere al menos un mes de PD condicional")

    return curva