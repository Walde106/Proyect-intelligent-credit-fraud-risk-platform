"""Distribución de pérdida crediticia a doce meses, en una sola moneda."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import fsum, inf, isfinite, sqrt
from statistics import NormalDist

import numpy as np
from numpy.typing import NDArray

from .correlation import combinar_factores


@dataclass(frozen=True)
class Exposicion:
    deudor: str
    pd_12m: float
    ead: float
    lgd: float
    rho: float

    def __post_init__(self) -> None:
        if not self.deudor.strip():
            raise ValueError("Falta el identificador del deudor")
        for nombre in ("pd_12m", "lgd", "rho"):
            valor = getattr(self, nombre)
            if isinstance(valor, bool) or not 0 <= valor <= 1:
                raise ValueError(f"{nombre} debe estar entre cero y uno")
        if isinstance(self.ead, bool) or not isfinite(self.ead) or self.ead < 0:
            raise ValueError("La EAD debe ser finita y no negativa")


@dataclass(frozen=True)
class Simulacion:
    perdidas: NDArray[np.float64]
    el_analitica: float

    @property
    def media(self) -> float:
        return float(self.perdidas.mean())

    @property
    def desviacion(self) -> float:
        return float(self.perdidas.std(ddof=1))

    @property
    def error_estandar(self) -> float:
        return self.desviacion / sqrt(len(self.perdidas))


def _umbral(pd: float) -> float:
    if pd == 0:
        return -inf
    if pd == 1:
        return inf
    return NormalDist().inv_cdf(pd)


def simular_perdidas(
    cartera: Sequence[Exposicion],
    *,
    factor_comun: bool,
    simulaciones: int = 100_000,
    semilla: int = 42,
    lote: int = 4096,
) -> Simulacion:
    """Devuelve una pérdida por trayectoria y su esperanza analítica.

    Una exposición por deudor. El orden por identificador y las secuencias
    aleatorias separadas para M y epsilon permiten cambiar el lote y el
    orden de entrada conservando las mismas trayectorias.
    """
    if not cartera or len({e.deudor for e in cartera}) != len(cartera):
        raise ValueError("Se requiere una cartera con identificadores únicos")
    if type(simulaciones) is not int or simulaciones < 2:
        raise ValueError("Se requieren al menos dos simulaciones")
    if type(lote) is not int or lote < 1:
        raise ValueError("El tamaño de lote debe ser un entero positivo")
    if type(semilla) is not int or semilla < 0:
        raise ValueError("La semilla debe ser un entero no negativo")

    exposiciones = sorted(cartera, key=lambda e: e.deudor)
    severidades = np.array([e.ead * e.lgd for e in exposiciones])
    el = fsum(e.pd_12m * e.ead * e.lgd for e in exposiciones)
    umbrales = np.array([_umbral(e.pd_12m) for e in exposiciones])
    rhos = np.array([e.rho for e in exposiciones])
    carga_comun = np.sqrt(rhos)
    carga_individual = np.sqrt(1.0 - rhos)

    sem_comun, sem_individual = np.random.SeedSequence(semilla).spawn(2)
    rng_comun = np.random.default_rng(sem_comun)
    rng_individual = np.random.default_rng(sem_individual)
    perdidas = np.empty(simulaciones, dtype=float)

    for inicio in range(0, simulaciones, lote):
        fin = min(inicio + lote, simulaciones)
        z = rng_individual.standard_normal((fin - inicio, len(exposiciones)))
        if factor_comun:
            m = rng_comun.standard_normal((fin - inicio, 1))
            z = combinar_factores(m, z, carga_comun, carga_individual)
        perdidas[inicio:fin] = ((z < umbrales) * severidades).sum(axis=1)

    return Simulacion(perdidas, el)
