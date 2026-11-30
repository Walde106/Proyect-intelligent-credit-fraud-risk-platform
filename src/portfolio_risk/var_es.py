"""Cuantil empírico y media de la cola superior para pérdidas equiprobables."""

from dataclasses import dataclass
from fractions import Fraction
from math import ceil, isfinite

import numpy as np
from numpy.typing import ArrayLike


@dataclass(frozen=True)
class RiesgoCola:
    var: float
    es: float
    capital_economico: float


def medir_cola(
    perdidas: ArrayLike, *, confianza: float, el_analitica: float
) -> RiesgoCola:
    """Capital a un horizonte = VaR menos EL analítica del mismo horizonte.

    El VaR es el menor valor cuya frecuencia acumulada alcanza la confianza.
    ES incluye solo la masa necesaria en el umbral para completar la cola.
    """
    if not 0 < confianza < 1:
        raise ValueError("La confianza debe estar estrictamente entre cero y uno")
    if not isfinite(el_analitica) or el_analitica < 0:
        raise ValueError("La EL analítica debe ser finita y no negativa")
    muestra = np.asarray(perdidas, dtype=float)
    if muestra.ndim != 1 or muestra.size == 0:
        raise ValueError("Se requiere un vector de pérdidas no vacío")
    if not np.isfinite(muestra).all() or (muestra < 0).any():
        raise ValueError("Las pérdidas deben ser finitas y no negativas")

    # El cálculo racional del rango evita saltar al siguiente valor en un
    # límite decimal exacto, por ejemplo 100 observaciones al 56 %.
    nivel = Fraction(str(confianza))
    n = len(muestra)
    indice = ceil(n * nivel) - 1
    ordenada = np.partition(muestra, indice)
    var = float(ordenada[indice])
    masa_cola = float(n * (1 - nivel))
    exceso = np.sum(ordenada[indice + 1:] - var, dtype=float)
    es = var + float(exceso) / masa_cola
    return RiesgoCola(var, es, var - el_analitica)
