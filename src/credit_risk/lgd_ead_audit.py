"""Controles descriptivos sobre registros de préstamos con castigo observado."""
import numpy as np
import pandas as pd

IMPORTES = ["funded_amnt", "total_rec_prncp", "out_prncp", "recoveries", "collection_recovery_fee"]
FECHAS = ["last_pymnt_d", "settlement_date"]


def auditar(datos):
    filas = datos.loc[datos["castigado"].eq(1)]
    if filas.empty or not filas["id"].is_unique:
        raise ValueError("Revisar población de castigos e identificadores.")
    cobertura, relaciones = [], []
    for anio, grupo in filas.groupby("anio_fondeo", sort=True):
        numeros = {}
        for campo in IMPORTES:
            original = grupo[campo]
            valores = pd.to_numeric(original, errors="coerce")
            validos = valores.where(np.isfinite(valores))
            numeros[campo] = validos
            cobertura.append(dict(anio_fondeo=anio, campo=campo, prestamos=len(grupo),
                presentes=int(validos.notna().sum()), ausentes=int(original.isna().sum()),
                invalidos=int((original.notna() & validos.isna()).sum()),
                ceros=int(validos.eq(0).sum()), negativos=int(validos.lt(0).sum())))
        for campo in FECHAS:
            original = grupo[campo]
            fecha = pd.to_datetime(original, format="%b-%Y", errors="coerce")
            cobertura.append(dict(anio_fondeo=anio, campo=campo, prestamos=len(grupo),
                presentes=int(fecha.notna().sum()), ausentes=int(original.isna().sum()),
                invalidos=int((original.notna() & fecha.isna()).sum())))
        recupero = numeros["recoveries"]
        costo = numeros["collection_recovery_fee"]
        par = recupero.notna() & costo.notna()
        saldo = numeros["funded_amnt"] - numeros["total_rec_prncp"]
        relaciones.append(dict(anio_fondeo=anio, castigados=len(grupo),
            recuperos_informados=int(recupero.notna().sum()),
            recuperos_positivos=int(recupero.gt(0).sum()),
            pares_recupero_comision=int(par.sum()),
            comision_mayor_que_recupero=int((par & costo.gt(recupero)).sum()),
            saldo_al_corte_informado=int(numeros["out_prncp"].notna().sum()),
            saldo_al_corte_cero=int(numeros["out_prncp"].eq(0).sum()),
            principal_por_diferencia_disponible=int(saldo.notna().sum()),
            principal_por_diferencia_negativo=int(saldo.lt(0).sum())))
    return pd.DataFrame(cobertura), pd.DataFrame(relaciones)
