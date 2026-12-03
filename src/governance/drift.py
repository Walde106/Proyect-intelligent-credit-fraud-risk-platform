"""Comparación retrospectiva de cohortes con el scorecard y las bandas congeladas."""

import numpy as np
import pandas as pd

from credit_risk.pd_model import predecir
from credit_risk.target import etiquetar
from credit_risk.woe import grupos


# Umbrales ilustrativos para priorizar revisión, en unidades de cada métrica.
LIMITES = {"faltantes": 0.05, "mezcla_plazo": 0.10, "deriva_bandas": 0.10,
           "brecha_calibracion": 0.02, "aumento_brier": 0.01}
RESPUESTAS = {
    "faltantes": ("Datos", "Verificar cobertura y cambios en la captura del campo."),
    "mezcla_plazo": ("Riesgo de crédito", "Revisar la composición por plazo y su origen."),
    "deriva_bandas": ("Validación de modelos", "Identificar las bandas con mayor cambio de peso."),
    "brecha_calibracion": ("Validación de modelos", "Contrastar calibración por plazo y por banda."),
    "aumento_brier": ("Validación de modelos", "Investigar mezcla, calibración y desenlaces."),
}


def comparar_distribuciones(base, actual):
    """Distancia de variación total y proporciones por nivel, incluidos niveles nuevos."""
    if base.empty or actual.empty:
        raise ValueError("Las dos cohortes deben tener observaciones.")
    proporciones = pd.concat(
        [s.value_counts(normalize=True, dropna=False) for s in (base, actual)], axis=1,
        keys=["referencia", "periodo"],
    ).fillna(0.0).sort_index()
    cambio = proporciones.periodo - proporciones.referencia
    return {"distancia_tv": float(cambio.abs().sum() / 2),
            "proporciones": proporciones.to_dict(orient="index")}


def desempeno_retro(artefacto, filas):
    """Evalúa el evento final únicamente cuando toda la cohorte tiene desenlace."""
    if filas.empty:
        raise ValueError("La cohorte está vacía.")
    y, revisar = etiquetar(filas["loan_status"])
    if revisar.any():
        raise ValueError("Existen estados sin clasificar. Revisá el contrato de etiquetas.")
    n = len(filas)
    cerrados = int(y.notna().sum())
    salida = dict(n=n, con_desenlace=cerrados, cobertura=cerrados / n, metricas=None)
    if cerrados == n:
        p = predecir(artefacto, filas)
        y = y.to_numpy(dtype=float)
        if not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
            raise ValueError("Las predicciones del scorecard deben ser probabilidades finitas.")
        salida["metricas"] = dict(brier=float(np.mean((p - y) ** 2)), prob_media=float(p.mean()),
                                  observado=float(y.mean()), brecha=float(np.mean(p - y)))
    return salida


def monitorear(artefacto, referencia, actual):
    """Usa todas las altas para las entradas y el estado final del extracto para desempeño."""
    reglas, _ = artefacto
    alertas = []

    def evaluar(tipo, campo, valor):
        # Los cambios en faltantes y Brier se evalúan en la dirección del deterioro.
        if valor >= LIMITES[tipo] - 1e-12:
            responsable, decision = RESPUESTAS[tipo]
            alertas.append(dict(tipo=tipo, campo=campo, valor=valor, limite=LIMITES[tipo],
                                responsable=responsable, decision=decision))

    variables = {}
    for campo, regla in reglas.items():
        base, periodo = referencia[campo], actual[campo]
        dist = comparar_distribuciones(grupos(base, regla), grupos(periodo, regla))
        faltantes_base, faltantes_periodo = float(base.isna().mean()), float(periodo.isna().mean())
        delta = faltantes_periodo - faltantes_base
        variables[campo] = dict(**dist, faltantes_ref=faltantes_base,
                                faltantes_periodo=faltantes_periodo, delta_faltantes=delta)
        evaluar("faltantes", campo, delta)
        evaluar("deriva_bandas", campo, dist["distancia_tv"])

    def plazos(tabla):
        return tabla["term"].astype("string").str.strip().replace("", pd.NA).fillna("(sin dato)")

    mezcla = comparar_distribuciones(plazos(referencia), plazos(actual))
    evaluar("mezcla_plazo", "term", mezcla["distancia_tv"])
    base_perf = desempeno_retro(artefacto, referencia)
    periodo_perf = desempeno_retro(artefacto, actual)
    m0, m1 = base_perf["metricas"], periodo_perf["metricas"]
    if m1 is not None:
        evaluar("brecha_calibracion", "cartera", abs(m1["brecha"]))
    if m0 is not None and m1 is not None:
        evaluar("aumento_brier", "cartera", m1["brier"] - m0["brier"])
    return dict(variables=variables, mezcla_plazo=mezcla, desempeno_referencia=base_perf,
                desempeno_periodo=periodo_perf, alertas=alertas)
