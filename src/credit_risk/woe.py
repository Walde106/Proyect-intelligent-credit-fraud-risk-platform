import numpy as np
import pandas as pd

from credit_risk.features import CAMPOS, NUMERICAS


def grupos(serie, regla):
    if "cortes" in regla:
        valores = pd.to_numeric(serie, errors="raise")
        return pd.cut(valores, [-np.inf, *regla["cortes"], np.inf],
                      labels=False).astype("Int64").astype("string").fillna("ausente")
    valores = serie.astype("string").str.strip()
    return valores.where(valores.isin(regla["niveles"]), "otros").mask(valores.isna(), "ausente")


def ajustar_woe(x, y, bandas=5):
    if not x.index.equals(y.index) or set(y.unique()) != {0, 1}:
        raise ValueError("Desarrollo requiere índices alineados y ambas clases.")
    reglas = {}
    for campo in CAMPOS:
        serie = x[campo]
        if campo in NUMERICAS:
            valores = pd.to_numeric(serie, errors="raise").dropna()
            cortes = valores.quantile(np.arange(1, bandas) / bandas).unique()
            # Un corte en el mínimo permite separar los ceros cuando hay una masa puntual.
            regla = {"cortes": sorted(float(v) for v in cortes if v < valores.max())}
        else:
            frecuencias = serie.astype("string").str.strip().value_counts()
            regla = {"niveles": frecuencias[frecuencias >= max(2, len(x) * 0.005)].index.tolist()}
        grupo = grupos(serie, regla)
        tabla = y.groupby(grupo).agg(["size", "sum"]).astype(float)
        malos = tabla["sum"] + 0.5
        buenos = tabla["size"] - tabla["sum"] + 0.5
        p_buenos, p_malos = buenos / buenos.sum(), malos / malos.sum()
        woe = np.log(p_buenos / p_malos)
        regla.update(woe=woe.to_dict(), iv=float(((p_buenos - p_malos) * woe).sum()))
        reglas[campo] = regla
    return reglas


def transformar(x, reglas):
    return pd.DataFrame({campo: grupos(x[campo], regla).map(regla["woe"]).fillna(0.).astype(float)
                         for campo, regla in reglas.items()}, index=x.index)
