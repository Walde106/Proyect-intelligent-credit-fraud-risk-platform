"""Auditoría descriptiva por grupo de la regla simulada sobre préstamos originados."""

import numpy as np
import pandas as pd


def _resumir(numeradores, denominadores, pesos):
    """Remuestreo de meses completos, manteniendo fija la regla y el modelo."""
    total = int(denominadores.sum())
    numerador = float(numeradores.sum())
    meses = int(np.count_nonzero(denominadores))
    resultado = dict(numerador=numerador, denominador=total, meses_con_soporte=meses,
                     estimacion=numerador / total if total else None, ic95=None)
    # Convenciones de presentación del ejercicio. Las estimaciones siguen visibles.
    if total < 30 or meses < 6:
        return resultado
    den = pesos @ denominadores
    valido = den > 0
    replicas = (pesos[valido] @ numeradores) / den[valido]
    resultado["ic95"] = np.quantile(replicas, [0.025, 0.975]).tolist()
    return resultado


def auditar_grupos(datos, *, umbral=0.15, semilla=42):
    """Recibe un registro evaluable por préstamo. Castigo=1, alerta si p >= umbral.

    Los intervalos son percentiles ilustrativos de 2.000 remuestreos por mes.
    Se expresan como proporciones, incluida la brecha p media menos tasa observada.
    El mes debe representar una cohorte calendario (por ejemplo '2012-03').
    """
    if not 0 <= umbral <= 1 or datos.empty:
        raise ValueError("Se requieren filas y un umbral entre 0 y 1.")
    if not datos.index.is_unique:
        raise ValueError("Se requiere un identificador único por préstamo.")
    df = datos.loc[:, ["grupo", "mes", "p", "y"]].copy()
    p = df["p"].to_numpy(dtype=float)
    if not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("Las probabilidades deben ser finitas y estar entre 0 y 1.")
    if not df.y.isin([0, 1]).all() or df.mes.isna().any():
        raise ValueError("Se requieren desenlaces binarios y meses observados.")
    df["grupo"] = df.grupo.astype("string").str.strip().replace("", pd.NA).fillna("(sin dato)")
    meses = pd.Index(sorted(df.mes.unique()))
    rng = np.random.default_rng(semilla)
    pesos = rng.multinomial(len(meses), np.full(len(meses), 1 / len(meses)), size=2000)
    alerta = p >= umbral
    castigo = df.y.to_numpy(dtype=int)
    df = df.assign(n=1, seleccion=(~alerta).astype(int), castigo=castigo,
                   pago=1-castigo, fp=alerta*(1-castigo), fn=(~alerta)*castigo,
                   esperado=p, brecha=p-castigo)
    grupos = {}
    for grupo, filas in df.groupby("grupo", sort=True):
        cols = ["n", "seleccion", "castigo", "pago", "fp", "fn", "esperado", "brecha"]
        mensual = filas.groupby("mes")[cols].sum().reindex(meses, fill_value=0)
        medidas = {}
        for nombre, numerador, denominador in (
            ("seleccion", "seleccion", "n"), ("fpr", "fp", "pago"), ("fnr", "fn", "castigo"),
            ("prob_media", "esperado", "n"), ("tasa_castigo", "castigo", "n"),
            ("brecha_calibracion", "brecha", "n"),
        ):
            medidas[nombre] = _resumir(mensual[numerador].to_numpy(),
                                        mensual[denominador].to_numpy(), pesos)
        grupos[str(grupo)] = dict(n=len(filas), proporcion=len(filas)/len(df), metricas=medidas)
    return grupos
