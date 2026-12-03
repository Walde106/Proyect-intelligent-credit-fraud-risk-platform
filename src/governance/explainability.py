"""Explicación local exacta del scorecard logístico de castigo observado."""

import json
from hashlib import sha256
from math import exp, fsum, isfinite

import numpy as np

from credit_risk.pd_model import predecir
from credit_risk.woe import transformar

METHOD = "woe-logit-centrado-v1"


def explicar_scorecard(artefacto, caso, referencia, *, version_modelo, version_referencia):
    """Explica una fila contra el WoE medio por campo de una referencia identificada.

    El índice de la referencia contiene IDs únicos de texto. Su huella identifica
    IDs y valores WoE efectivamente usados, en un orden canónico. La salida solo
    contiene agregados de la referencia. El modelo debe predecir la clase 1 = castigo.
    """
    if len(caso) != 1 or referencia.empty:
        raise ValueError("Se requiere un caso y una referencia con observaciones.")
    if not version_modelo.strip() or not version_referencia.strip():
        raise ValueError("Identificá las versiones del modelo y de la referencia.")
    if not referencia.index.is_unique or not all(isinstance(i, str) and i.strip()
                                                  for i in referencia.index):
        raise ValueError("La referencia requiere identificadores de texto únicos.")
    reglas, modelo = artefacto
    campos = list(reglas)
    if (list(modelo.feature_names_in_) != campos or list(modelo.classes_) != [0, 1]
            or modelo.coef_.shape != (1, len(campos))):
        raise ValueError("La logística, el orden de campos o las clases difieren del scorecard.")
    for tabla in (caso, referencia):
        if not tabla.columns.is_unique or not set(campos).issubset(tabla.columns):
            raise ValueError("Faltan predictores o hay columnas duplicadas.")

    ref = transformar(referencia.sort_index(), reglas)
    fila = transformar(caso, reglas).iloc[0].to_numpy()
    if not np.isfinite(ref.to_numpy()).all() or not np.isfinite(fila).all():
        raise ValueError("Se requieren valores WoE finitos.")
    huella = sha256()
    huella.update(json.dumps(campos, ensure_ascii=True).encode() + b"\n")
    for identificador, *valores in ref.itertuples(name=None):
        registro = [identificador, *[float(v).hex() for v in valores]]
        huella.update(json.dumps(registro, ensure_ascii=True).encode() + b"\n")

    medias = ref.mean().to_numpy()
    beta = modelo.coef_[0]
    base = float(modelo.intercept_[0] + beta @ medias)
    aportes = dict(zip(campos, map(float, beta * (fila - medias)), strict=True))
    margen = fsum([base, *aportes.values()])
    if not isfinite(margen):
        raise ValueError("El margen reconstruido debe ser finito.")
    prob = 1 / (1 + exp(-margen)) if margen >= 0 else exp(margen) / (1 + exp(margen))
    original = float(predecir(artefacto, caso)[0])
    np.testing.assert_allclose(margen, modelo.decision_function(transformar(caso, reglas))[0],
                               rtol=0, atol=1e-10)
    np.testing.assert_allclose(prob, original, rtol=0, atol=1e-12)
    return {
        "metodo": METHOD, "modelo": version_modelo, "referencia": version_referencia,
        "filas_referencia": len(ref), "sha256_referencia_woe": huella.hexdigest(),
        "escala": "log_odds_castigo", "margen_referencia": base, "aportes": aportes,
        "margen_reconstruido": margen, "probabilidad_reconstruida": prob,
        "probabilidad_scorecard": original,
    }
