"""Escenarios macroeconómicos sintéticos para la demostración ICFRM."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from math import fsum, isclose, isfinite
from numbers import Real

from .pd_term_structure import PeriodoPD, construir_curva_pd


NOMBRES_ESCENARIOS = frozenset({"favorable", "base", "adverso"})
SENSIBILIDAD_DESEMPLEO = 0.25


@dataclass(frozen=True)
class EscenarioMacro:
    nombre: str
    peso: float
    fecha_disponibilidad: date
    referencia: str
    brecha_desempleo_pp: tuple[float, ...]


@dataclass(frozen=True)
class ProyeccionEscenario:
    escenario: EscenarioMacro
    fecha_corte: date
    curva: tuple[PeriodoPD, ...]


def construir_proyecciones(
    escenarios: Sequence[EscenarioMacro],
    pd_base: Sequence[float],
    fecha_corte: date,
) -> dict[str, ProyeccionEscenario]:
    """Proyecta cada escenario desde el mes siguiente al corte.

    Cada brecha se expresa en puntos porcentuales respecto del escenario
    base del mismo mes. La referencia identifica la versión de los insumos.
    """
    nombres = {escenario.nombre for escenario in escenarios}
    if nombres != NOMBRES_ESCENARIOS or len(escenarios) != len(nombres):
        raise ValueError("Se requiere un escenario favorable, uno base y uno adverso")

    # Reutiliza las validaciones de tipo, rango y horizonte del paso 5.3.
    curva_base = construir_curva_pd(pd_base)
    proyecciones = {}

    for escenario in escenarios:
        nombre = escenario.nombre
        peso = escenario.peso

        if isinstance(peso, bool) or not isinstance(peso, Real):
            raise TypeError(f"{nombre}: el peso debe ser numérico")
        if not 0 <= peso <= 1:
            raise ValueError(f"{nombre}: peso fuera del intervalo [0, 1]")
        if escenario.fecha_disponibilidad > fecha_corte:
            raise ValueError(f"{nombre}: escenario posterior al corte")
        if not escenario.referencia.strip():
            raise ValueError(f"{nombre}: falta la referencia de los insumos")

        brechas = escenario.brecha_desempleo_pp
        if len(brechas) != len(curva_base):
            raise ValueError(f"{nombre}: horizonte distinto del de la curva base")

        ajustadas = []
        for periodo, brecha in zip(curva_base, brechas, strict=True):
            if isinstance(brecha, bool) or not isinstance(brecha, Real):
                raise TypeError(f"{nombre}, mes {periodo.mes}: brecha no numérica")
            if not isfinite(brecha):
                raise ValueError(f"{nombre}, mes {periodo.mes}: brecha no finita")
            if nombre == "base" and brecha != 0:
                raise ValueError("La brecha del escenario base debe ser cero")

            factor = 1.0 + SENSIBILIDAD_DESEMPLEO * brecha
            pd_ajustada = periodo.pd_condicional * factor
            if factor < 0 or not 0 <= pd_ajustada <= 1:
                raise ValueError(f"{nombre}, mes {periodo.mes}: ajuste fuera de rango")
            ajustadas.append(pd_ajustada)

        proyecciones[nombre] = ProyeccionEscenario(
            escenario=escenario,
            fecha_corte=fecha_corte,
            curva=tuple(construir_curva_pd(ajustadas)),
        )

    peso_total = fsum(escenario.peso for escenario in escenarios)
    if not isclose(peso_total, 1.0, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError("Los pesos de los escenarios deben sumar uno")

    return proyecciones