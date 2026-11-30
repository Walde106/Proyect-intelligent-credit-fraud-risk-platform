"""Ejecutar desde una instalación editable del proyecto."""
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from credit_risk.features import CAMPOS
from credit_risk.pd_model import ajustar, predecir
from credit_risk.sample import cargar_muestra
from credit_risk.validation import ic_auc_por_mes, metricas


def main():
    raiz = Path(__file__).resolve().parents[1]
    datos, ref = cargar_muestra(raiz)
    dev = datos.loc[datos.anio_fondeo.eq(2010)]
    artefacto = ajustar(dev[CAMPOS], dev.castigado)
    reglas, modelo = artefacto
    cortes = np.unique(np.quantile(predecir(artefacto, dev[CAMPOS]), np.arange(1, 10)/10))
    carpeta = raiz / "outputs/metrics/scorecard_v1"
    carpeta.mkdir(parents=True, exist_ok=True)
    paquete = dict(version=1, sha256_muestra=ref["sha256_muestra"], campos=CAMPOS,
                   artefacto=artefacto, cortes_deciles=cortes)
    ruta = carpeta / "scorecard.pkl"
    ruta.write_bytes(pickle.dumps(paquete))
    recuperado = pickle.loads(ruta.read_bytes())["artefacto"]
    filas, tablas, sensibilidad = [], [], []
    for anio, grupo in datos.groupby("anio_fondeo"):
        y = grupo.castigado.to_numpy(dtype=int)
        p = predecir(artefacto, grupo[CAMPOS])
        np.testing.assert_array_equal(p, predecir(recuperado, grupo[CAMPOS]))
        for nombre, prob in [("scorecard", p), ("constante_2010", np.full(len(y), dev.castigado.mean()))]:
            fila = dict(anio=anio, modelo=nombre, **metricas(y, prob))
            if anio != 2010 and nombre == "scorecard":
                fila["auc_ic_inf"], fila["auc_ic_sup"] = ic_auc_por_mes(y, p, grupo.mes.to_numpy())
            filas.append(fila)
        detalle = pd.DataFrame(dict(banda=1+np.searchsorted(cortes, p), y=y, p=p))
        tabla = detalle.groupby("banda").agg(prestamos=("y","size"), castigos=("y","sum"),
                                             observado=("y","mean"), estimado=("p","mean"))
        tablas.append(tabla.assign(anio=anio).reset_index())
        if anio == 2011:
            for n in (3, 5, 10):
                candidato = artefacto if n == 5 else ajustar(dev[CAMPOS], dev.castigado, n)
                sensibilidad.append(dict(bandas=n, **metricas(y, predecir(candidato, grupo[CAMPOS]))))
            for campo in ["term", "emp_length"]:
                segmentos = grupo[campo].isna() if campo == "emp_length" else grupo[campo].str.strip()
                for nivel in segmentos.unique():
                    mascara = segmentos.eq(nivel).to_numpy(dtype=bool)
                    if np.unique(y[mascara]).size == 2:
                        sensibilidad.append(dict(campo=campo, nivel=str(nivel), **metricas(y[mascara], p[mascara])))
    resumen = pd.DataFrame(filas)
    resumen.to_csv(carpeta / "metricas.csv", index=False)
    pd.concat(tablas).to_csv(carpeta / "calibracion.csv", index=False)
    pd.DataFrame(sensibilidad).to_csv(carpeta / "sensibilidad_2011.csv", index=False)
    pd.DataFrame({"campo": CAMPOS, "iv": [reglas[c]["iv"] for c in CAMPOS],
                  "coeficiente": modelo.coef_[0]}).to_csv(carpeta / "coeficientes.csv", index=False)
    print(resumen.round(4).to_string(index=False))
    print("Artefacto recargado y probabilidades reproducidas. Resultados:", carpeta)


if __name__ == "__main__":
    main()
