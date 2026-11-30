"""Explicaciones por préstamo y resumen por predictor de originación."""
import hashlib
import json

import numpy as np
import pandas as pd
from scipy.special import expit
from xgboost import DMatrix

from credit_risk.features import CATEGORICAS, NUMERICAS


def explicar_validacion(modelo, x, val, salida, huella):
    muestra = val.sort_values("id").sample(n=min(1000, len(val)), random_state=42)
    entradas = x.loc[muestra.index]
    transformador, clasificador = modelo.steps[0][1], modelo.steps[1][1]
    matriz = DMatrix(transformador.transform(entradas))
    booster = clasificador.get_booster()
    aportes = booster.predict(matriz, pred_contribs=True).astype(float)
    margen = booster.predict(matriz, output_margin=True)
    categorias = transformador.named_transformers_["categoricas"].categories_
    anchos = [1] * len(NUMERICAS) + [len(niveles) for niveles in categorias]
    if sum(anchos) + 1 != aportes.shape[1]:
        raise ValueError("Revisar la correspondencia entre predictores y columnas transformadas.")
    bloques = np.split(aportes[:, :-1], np.cumsum(anchos)[:-1], axis=1)
    campos = NUMERICAS + CATEGORICAS
    por_campo = pd.DataFrame({campo: bloque.sum(axis=1) for campo, bloque in zip(campos, bloques)})
    base = aportes[:, -1]
    reconstruido = base + por_campo.sum(axis=1).to_numpy()
    np.testing.assert_allclose(reconstruido, margen, atol=1e-5, rtol=1e-5)
    prob = modelo.predict_proba(entradas)[:, 1]
    np.testing.assert_allclose(expit(reconstruido), prob, atol=1e-6, rtol=1e-5)
    resumen = pd.DataFrame({
        "media_absoluta_log_odds": por_campo.abs().mean(),
        "media_con_signo_log_odds": por_campo.mean(),
        "fraccion_aporte_positivo": por_campo.gt(0).mean(),
    }).sort_values("media_absoluta_log_odds", ascending=False)
    resumen.index.name = "campo"
    detalle = muestra[["id"]].reset_index(drop=True).assign(base_log_odds=base, probabilidad=prob)
    carpeta = salida / "explicacion_2011"
    carpeta.mkdir(parents=True, exist_ok=True)
    detalle.join(por_campo).to_csv(carpeta / "detalle_local.csv", index=False)
    resumen.to_csv(carpeta / "resumen.csv")
    sha = hashlib.sha256(("\n".join(sorted(muestra.id)) + "\n").encode()).hexdigest()
    control = dict(anio=2011, prestamos=len(muestra), semilla=42, sha256_ids=sha,
                   sha256_muestra_completa=huella, escala="log_odds_castigo",
                   error_max_margen=float(np.max(np.abs(reconstruido-margen))),
                   error_max_probabilidad=float(np.max(np.abs(expit(reconstruido)-prob))))
    (carpeta / "control.json").write_text(json.dumps(control, indent=2), encoding="utf-8")
    print("Explicación de validación verificada:", len(muestra), "préstamos.")
    print(resumen.round(5).to_string())
