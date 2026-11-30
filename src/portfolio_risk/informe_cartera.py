"""Cartera sintética y atribución del ES por segmentos fijados al corte."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from math import fsum

import numpy as np

from .monte_carlo import Exposicion, simular_perdidas
from .var_es import medir_cola

CARTERA_DEMO = (
    Exposicion("A", pd_12m=0.02, ead=10_000, lgd=0.40, rho=0.20),
    Exposicion("B", pd_12m=0.05, ead=8_000, lgd=0.50, rho=0.20),
    Exposicion("C", pd_12m=0.10, ead=5_000, lgd=0.60, rho=0.20),
)
SEGMENTOS_DEMO = {"A": "PD hasta 5 %", "B": "PD hasta 5 %", "C": "PD superior a 5 %"}


@dataclass(frozen=True)
class AporteSegmento:
    segmento: str
    ead: float
    el_analitica: float
    media_simulada: float
    aporte_es: float


def aportes_segmentos(
    cartera: Sequence[Exposicion],
    segmentos: Mapping[str, str],
    *,
    confianza: float = 0.99,
    factor_comun: bool = True,
    simulaciones: int = 100_000,
    semilla: int = 42,
) -> list[AporteSegmento]:
    """Promedia las pérdidas por segmento sobre la misma cola de cartera.

    Para esta cartera pequeña, revalúa conservando todos los deudores y
    sorteos; pone EAD cero fuera del segmento. Cada empate en el VaR tiene
    el mismo peso fraccional. El costo crece con el número de segmentos.
    """
    if segmentos.keys() != {e.deudor for e in cartera} or not all(segmentos.values()):
        raise ValueError("Se requiere un segmento explícito para cada deudor")
    opciones = dict(factor_comun=factor_comun, simulaciones=simulaciones, semilla=semilla)
    muestra = simular_perdidas(cartera, **opciones)
    cola = medir_cola(muestra.perdidas, confianza=confianza, el_analitica=muestra.el_analitica)
    sobre = muestra.perdidas > cola.var
    iguales = muestra.perdidas == cola.var
    masa = float(len(sobre) * (1 - Fraction(str(confianza))))
    peso_empate = (masa - np.count_nonzero(sobre)) / np.count_nonzero(iguales)
    pesos = (sobre + iguales * peso_empate) / masa

    filas = []
    reconstruida = np.zeros_like(muestra.perdidas)
    for nombre in sorted(set(segmentos.values())):
        aislada = tuple(
            e if segmentos[e.deudor] == nombre else replace(e, ead=0.0) for e in cartera
        )
        parte = simular_perdidas(aislada, **opciones)
        reconstruida += parte.perdidas
        filas.append(AporteSegmento(
            nombre, fsum(e.ead for e in aislada), parte.el_analitica, parte.media,
            float(np.sum(parte.perdidas * pesos)),
        ))
    if not np.allclose(reconstruida, muestra.perdidas, rtol=1e-12, atol=1e-10):
        raise ArithmeticError("Las pérdidas segmentadas difieren de la cartera por trayectoria")
    if not np.isclose(fsum(f.aporte_es for f in filas), cola.es, rtol=1e-12, atol=1e-10):
        raise ArithmeticError("Los aportes segmentados difieren del Expected Shortfall")
    return filas
