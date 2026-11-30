"""Primera comparación temporal de XGBoost con el scorecard congelado."""
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
import xgboost
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

from credit_risk.explain import explicar_validacion
from credit_risk.features import CAMPOS, CATEGORICAS, NUMERICAS
from credit_risk.pd_model import predecir
from credit_risk.sample import cargar_muestra
from credit_risk.validation import metricas


def candidato(profundidad):
    transformar = ColumnTransformer([
        ("numericas", "passthrough", NUMERICAS),
        ("categoricas", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAS),
    ])
    return make_pipeline(transformar, XGBClassifier(
        max_depth=profundidad, n_estimators=150, learning_rate=0.04,
        objective="binary:logistic", eval_metric="logloss", tree_method="hist",
        random_state=42, n_jobs=2,
    ))


def main():
    raiz = Path(__file__).resolve().parents[1]
    datos, ref = cargar_muestra(raiz)
    base = raiz / "outputs/metrics"
    paquete = pickle.loads((base / "scorecard_v1/scorecard.pkl").read_bytes())
    if paquete["sha256_muestra"] != ref["sha256_muestra"] or paquete["campos"] != CAMPOS:
        raise ValueError("El scorecard guardado no corresponde a la muestra y los campos.")
    dev = datos[datos.anio_fondeo.eq(2010)]
    val = datos[datos.anio_fondeo.eq(2011)]
    x = datos[CAMPOS].copy()
    for campo in CATEGORICAS:
        x[campo] = x[campo].astype("string").str.strip().fillna("(sin dato)").astype(str)
    modelos, seleccion = {}, []
    for profundidad in [2, 3]:
        modelo = candidato(profundidad)
        modelo.fit(x.loc[dev.index], dev.castigado.to_numpy(dtype=int))
        modelos[profundidad] = modelo
        p = modelo.predict_proba(x.loc[val.index])[:, 1].astype(float)
        seleccion.append(dict(profundidad=profundidad, **metricas(val.castigado.to_numpy(dtype=int), p)))
    ganador = min(seleccion, key=lambda fila: (fila["log_loss"], fila["profundidad"]))
    modelo = modelos[ganador["profundidad"]]
    salida = base / "xgboost_v1"
    salida.mkdir(parents=True, exist_ok=True)
    print("Profundidad seleccionada por log loss 2011:", ganador["profundidad"])
    filas, bandas = [], []
    for nombre in ["xgboost", "scorecard"]:
        if nombre == "xgboost":
            p = modelo.predict_proba(x)[:, 1].astype(float)
        else:
            p = predecir(paquete["artefacto"], datos[CAMPOS])
        cortes = np.unique(np.quantile(p[dev.index], np.arange(1, 10)/10))
        for anio, grupo in datos.groupby("anio_fondeo"):
            y = grupo.castigado.to_numpy(dtype=int)
            prob = p[grupo.index]
            filas.append(dict(anio=anio, modelo=nombre, **metricas(y, prob)))
            detalle = pd.DataFrame(dict(banda=1+np.searchsorted(cortes, prob), y=y, p=prob))
            tabla = detalle.groupby("banda").agg(prestamos=("y", "size"), castigos=("y", "sum"),
                                                  observado=("y", "mean"), estimado=("p", "mean"))
            bandas.append(tabla.reset_index().assign(anio=anio, modelo=nombre))
    resumen = pd.DataFrame(filas)
    resumen["sesgo_pp"] = 100*(resumen.estimado-resumen.observado)
    resumen.to_csv(salida/"metricas.csv", index=False)
    pd.DataFrame(seleccion).to_csv(salida/"seleccion_2011.csv", index=False)
    pd.concat(bandas).to_csv(salida/"calibracion.csv", index=False)
    (salida/"ejecucion.json").write_text(json.dumps(dict(
        sha256_muestra=ref["sha256_muestra"], xgboost=xgboost.__version__,
        sklearn=sklearn.__version__, semilla=42, profundidad=ganador["profundidad"],
        n_estimators=150, learning_rate=0.04,
    ), indent=2), encoding="utf-8")
    print(resumen.round(4).to_string(index=False))
    explicar_validacion(modelo, x, val, salida, ref["sha256_muestra"])


if __name__ == "__main__":
    main()
