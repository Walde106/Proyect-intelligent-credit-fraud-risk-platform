"""Asignación trazable de etapa bajo la política académica ICFRM."""

from dataclasses import dataclass
from datetime import date

from .sicr import evaluar_sicr


VERSION_POLITICA = "0.1"


@dataclass(frozen=True)
class Expediente:
    prestamo_id: str
    fecha_corte: date
    fecha_disponibilidad: date
    referencia_evidencia: str
    dias_mora: int | None
    aumento_riesgo_vida: bool | None
    senal_cualitativa: bool | None
    deterioro_crediticio: bool | None
    referencia_refutacion_30: str = ""
    etapa_anterior: int | None = None
    referencia_cura: str = ""


@dataclass(frozen=True)
class DecisionEtapa:
    expediente: Expediente
    etapa: int | None
    motivos: tuple[str, ...]
    version_politica: str = VERSION_POLITICA


def asignar_etapa(expediente: Expediente) -> DecisionEtapa:
    e = expediente

    if not e.prestamo_id.strip():
        raise ValueError("El préstamo debe tener identificador")
    if e.etapa_anterior is not None and (
        type(e.etapa_anterior) is not int or e.etapa_anterior not in (1, 2, 3)
    ):
        raise ValueError("La etapa anterior debe ser 1, 2, 3 o None")
    if e.deterioro_crediticio is not None and type(e.deterioro_crediticio) is not bool:
        raise ValueError("deterioro_crediticio debe ser True, False o None")

    if e.fecha_disponibilidad > e.fecha_corte:
        return DecisionEtapa(e, None, ("evidencia_posterior_al_corte",))
    if not e.referencia_evidencia.strip():
        return DecisionEtapa(e, None, ("falta_referencia_evidencia",))

    sicr = evaluar_sicr(
        e.dias_mora,
        e.aumento_riesgo_vida,
        e.senal_cualitativa,
        e.referencia_refutacion_30,
    )

    if e.deterioro_crediticio is True:
        return DecisionEtapa(e, 3, ("deterioro_crediticio_documentado",))
    if e.dias_mora is not None and e.dias_mora >= 90:
        return DecisionEtapa(e, None, ("revisar_default_y_deterioro_mora_90",))
    if e.deterioro_crediticio is None:
        return DecisionEtapa(e, None, ("falta_evaluacion_deterioro",))
    if sicr.hay_sicr is None:
        return DecisionEtapa(e, None, sicr.motivos)

    etapa = 2 if sicr.hay_sicr else 1
    motivos = sicr.motivos

    if e.etapa_anterior is not None and etapa < e.etapa_anterior:
        if not e.referencia_cura.strip():
            return DecisionEtapa(e, None, ("falta_evidencia_cura", *motivos))
        motivos = (*motivos, "cura_documentada")

    return DecisionEtapa(e, etapa, motivos)
