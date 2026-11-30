"""Pérdida crediticia esperada por exposición para la demostración ICFRM."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import fsum, isfinite

from .macro_scenarios import ProyeccionEscenario


@dataclass(frozen=True)
class PerfilPerdida:
    ead: tuple[float, ...]
    lgd: tuple[float, ...]


@dataclass(frozen=True)
class ResultadoECL:
    por_escenario: dict[str, float]
    total_ponderado: float


def _validar_tasa(tie_anual: float) -> None:
    if not isfinite(tie_anual) or tie_anual <= -1:
        raise ValueError("La TIE anual debe ser finita y superior a -1")


def _ponderar(
    perdidas: dict[str, float],
    proyecciones: Mapping[str, ProyeccionEscenario],
) -> ResultadoECL:
    total = fsum(
        proyecciones[nombre].escenario.peso * perdida
        for nombre, perdida in perdidas.items()
    )
    return ResultadoECL(perdidas, total)


def calcular_ecl_etapas_1_2(
    etapa: int,
    vida_remanente_meses: int,
    tie_anual: float,
    proyecciones: Mapping[str, ProyeccionEscenario],
    perfiles: Mapping[str, PerfilPerdida],
) -> ResultadoECL:
    """Calcula ECL con PD marginal y LGD valorada al mes de default."""
    if type(etapa) is not int or etapa not in (1, 2):
        raise ValueError("Se requiere una decisión de etapa 1 o 2")
    if type(vida_remanente_meses) is not int or vida_remanente_meses < 1:
        raise ValueError("La vida remanente debe ser un número positivo de meses")
    if not proyecciones or perfiles.keys() != proyecciones.keys():
        raise ValueError("Se requiere un perfil por cada escenario proyectado")
    _validar_tasa(tie_anual)

    horizonte = min(12, vida_remanente_meses) if etapa == 1 else vida_remanente_meses
    perdidas = {}

    for nombre, proyeccion in proyecciones.items():
        perfil = perfiles[nombre]
        if min(len(proyeccion.curva), len(perfil.ead), len(perfil.lgd)) < horizonte:
            raise ValueError(f"{nombre}: cobertura insuficiente para {horizonte} meses")

        contribuciones = []
        for periodo in proyeccion.curva[:horizonte]:
            indice = periodo.mes - 1
            ead = perfil.ead[indice]
            lgd = perfil.lgd[indice]

            if not isfinite(ead) or ead < 0:
                raise ValueError(f"{nombre}, mes {periodo.mes}: EAD inválida")
            if not isfinite(lgd) or not 0 <= lgd <= 1:
                raise ValueError(f"{nombre}, mes {periodo.mes}: LGD inválida")

            descuento = (1.0 + tie_anual) ** (-periodo.mes / 12.0)
            contribuciones.append(periodo.pd_marginal * ead * lgd * descuento)

        perdidas[nombre] = fsum(contribuciones)

    return _ponderar(perdidas, proyecciones)


def calcular_ecl_etapa_3(
    importe_bruto: float,
    tie_anual: float,
    proyecciones: Mapping[str, ProyeccionEscenario],
    cobros_netos: Mapping[str, Sequence[float]],
) -> ResultadoECL:
    """Valora los cobros esperados desde el cierre hasta su último mes.

    La primera posición corresponde al mes 1. Un mes sin cobro lleva cero.
    Cada escenario incluye todos sus cobros, incluso los posteriores al
    vencimiento contractual.
    """
    if not isfinite(importe_bruto) or importe_bruto < 0:
        raise ValueError("El importe en libros bruto debe ser finito y no negativo")
    if not proyecciones or cobros_netos.keys() != proyecciones.keys():
        raise ValueError("Se requiere un calendario de cobros por escenario")
    _validar_tasa(tie_anual)

    perdidas = {}
    for nombre, flujos in cobros_netos.items():
        if len(flujos) == 0:
            raise ValueError(f"{nombre}: falta el calendario de cobros")
        if not all(isfinite(flujo) for flujo in flujos):
            raise ValueError(f"{nombre}: el calendario contiene un flujo no finito")

        valor_presente = fsum(
            flujo * (1.0 + tie_anual) ** (-mes / 12.0)
            for mes, flujo in enumerate(flujos, start=1)
        )
        perdidas[nombre] = importe_bruto - valor_presente

    return _ponderar(perdidas, proyecciones)