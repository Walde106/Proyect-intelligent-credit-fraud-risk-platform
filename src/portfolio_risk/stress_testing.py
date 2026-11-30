"""Sensibilidades individuales y escenario conjunto para la cartera académica."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from math import fsum

from .monte_carlo import Exposicion, simular_perdidas
from .var_es import RiesgoCola, medir_cola


@dataclass(frozen=True)
class EscenarioEstres:
    nombre: str
    factor_pd: float = 1.0
    aumento_lgd: float = 0.0
    aumento_rho: float = 0.0
    transferencia_a_c: float = 0.0


# La transferencia en USD sale de A y se suma a C. La EAD total se conserva.
PD = EscenarioEstres("PD", factor_pd=1.5)
LGD = EscenarioEstres("Severidad", aumento_lgd=0.10)
CONCENTRACION = EscenarioEstres("Concentración", transferencia_a_c=7000)
CORRELACION = EscenarioEstres("Correlación", aumento_rho=0.20)
CONJUNTO = EscenarioEstres(
    "Conjunto", factor_pd=PD.factor_pd, aumento_lgd=LGD.aumento_lgd,
    transferencia_a_c=CONCENTRACION.transferencia_a_c, aumento_rho=CORRELACION.aumento_rho,
)
ESCENARIOS = (EscenarioEstres("Base"), PD, LGD, CONCENTRACION, CORRELACION, CONJUNTO)


def aplicar_escenario(
    cartera_base: Sequence[Exposicion], escenario: EscenarioEstres
) -> tuple[Exposicion, ...]:
    """Aplica una sola vez cada cambio respecto de los parámetros originales."""
    por_id = {e.deudor: e for e in cartera_base}
    if not por_id or len(por_id) != len(cartera_base):
        raise ValueError("La cartera debe contener deudores únicos")
    transferencia = escenario.transferencia_a_c
    if transferencia:
        if not {"A", "C"}.issubset(por_id):
            raise ValueError("La transferencia requiere los deudores A y C")
        if not 0 <= transferencia <= por_id["A"].ead:
            raise ValueError("La transferencia debe estar entre cero y la EAD de A")

    cambios_ead = {"A": -transferencia, "C": transferencia}
    return tuple(
        replace(
            e,
            pd_12m=e.pd_12m * escenario.factor_pd,
            lgd=e.lgd + escenario.aumento_lgd,
            rho=e.rho + escenario.aumento_rho,
            ead=e.ead + cambios_ead.get(e.deudor, 0.0),
        )
        for e in cartera_base
    )


@dataclass(frozen=True)
class ResultadoEstres:
    escenario: str
    ead_total: float
    hhi_ead: float
    el_analitica: float
    cola: RiesgoCola


def evaluar_estres(
    cartera_base: Sequence[Exposicion], *, simulaciones: int = 100_000, semilla: int = 42
) -> list[ResultadoEstres]:
    """Compara colas al 99 % con factor gaussiano y las mismas innovaciones."""
    resultados = []
    for escenario in ESCENARIOS:
        cartera = aplicar_escenario(cartera_base, escenario)
        total = fsum(e.ead for e in cartera)
        if total <= 0:
            raise ValueError("El HHI requiere una EAD total positiva")
        hhi = fsum((e.ead / total) ** 2 for e in cartera)
        muestra = simular_perdidas(
            cartera, factor_comun=True, simulaciones=simulaciones, semilla=semilla
        )
        cola = medir_cola(muestra.perdidas, confianza=0.99, el_analitica=muestra.el_analitica)
        resultados.append(ResultadoEstres(escenario.nombre, total, hhi, muestra.el_analitica, cola))
    return resultados
