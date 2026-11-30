"""Importes acumulados por cohorte de fondeo, a la precisión del extracto."""
from decimal import Decimal, InvalidOperation

import pandas as pd


def importe(valor, campo):
    try:
        numero = Decimal(str(valor))
    except InvalidOperation as error:
        raise ValueError(f"Importe ausente o inválido en {campo}.") from error
    if not numero.is_finite():
        raise ValueError(f"Importe no finito en {campo}.")
    return numero


def resumir_recuperos(datos):
    prestamos = datos.loc[datos["castigado"].eq(1)]
    if prestamos.empty or prestamos["anio_fondeo"].isna().any():
        raise ValueError("Revisar castigos y años de fondeo.")
    if prestamos["id"].isna().any() or not prestamos["id"].is_unique:
        raise ValueError("Revisar identificadores de los préstamos castigados.")
    filas = []
    for anio, grupo in prestamos.groupby("anio_fondeo", sort=True):
        bruto = grupo["recoveries"].map(lambda v: importe(v, "recoveries"))
        comision = grupo["collection_recovery_fee"].map(lambda v: importe(v, "collection_recovery_fee"))
        filas.append(dict(cohorte=str(int(anio)), castigados=len(grupo),
                          recupero_bruto=sum(bruto), comision=sum(comision),
                          recupero_neto=sum(b - c for b, c in zip(bruto, comision))))
    columnas = ["castigados", "recupero_bruto", "comision", "recupero_neto"]
    filas.append({"cohorte": "Total", **{c: sum(f[c] for f in filas) for c in columnas}})
    for fila in filas:
        if fila["recupero_bruto"] - fila["comision"] != fila["recupero_neto"]:
            raise ValueError(f"Diferencia en la conciliación de {fila['cohorte']}.")
    return pd.DataFrame(filas)
