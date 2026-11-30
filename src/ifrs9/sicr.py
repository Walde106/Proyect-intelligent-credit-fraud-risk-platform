"""Evaluación de SICR para préstamos ordinarios de la demostración ICFRM."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EvaluacionSICR:
    hay_sicr: bool | None
    motivos: tuple[str, ...]


def evaluar_sicr(
    dias_mora: int | None,
    aumento_riesgo_vida: bool | None,
    senal_cualitativa: bool | None,
    referencia_refutacion_30: str = "",
) -> EvaluacionSICR:
    """Evalúa la evidencia de SICR disponible al cierre.

    Los dos indicadores son conclusiones de una evaluación documentada.
    None indica que la evaluación correspondiente está pendiente.
    La referencia identifica una refutación aprobada y trazable.
    """
    if dias_mora is not None and (type(dias_mora) is not int or dias_mora < 0):
        raise ValueError("dias_mora debe ser un entero no negativo o None")

    for indicador in (aumento_riesgo_vida, senal_cualitativa):
        if indicador is not None and type(indicador) is not bool:
            raise ValueError("Los indicadores deben ser True, False o None")

    refutada = bool(referencia_refutacion_30.strip())
    if refutada and (dias_mora is None or dias_mora <= 30):
        raise ValueError("La refutación de mora requiere más de 30 días")

    motivos = []
    if aumento_riesgo_vida is True:
        motivos.append("aumento_significativo_riesgo_vida")
    if senal_cualitativa is True:
        motivos.append("senal_cualitativa_sicr")
    if dias_mora is not None and dias_mora > 30 and not refutada:
        motivos.append("presuncion_mora_superior_30")

    if motivos:
        return EvaluacionSICR(True, tuple(motivos))

    faltantes = []
    if dias_mora is None:
        faltantes.append("faltan_dias_mora")
    if aumento_riesgo_vida is None:
        faltantes.append("falta_comparacion_riesgo_vida")
    if senal_cualitativa is None:
        faltantes.append("falta_evaluacion_cualitativa")

    if faltantes:
        return EvaluacionSICR(None, tuple(faltantes))

    motivo = "mora_refutada_sin_otros_indicios" if refutada else "sin_indicios_sicr"
    return EvaluacionSICR(False, (motivo,))