import json

import pandas as pd

from credit_risk.features import CAMPOS
from credit_risk.target import etiquetar
from data.ingestion import abrir_csv_verificado
from data.sample_manifest import construir_manifiesto


def cargar_muestra(raiz, campos_adicionales=()):
    docs = raiz / "docs/data_dictionary"
    fuente = docs / "002-fuente-lendingclub-accepted.json"
    ref = json.loads((docs / "003-muestra-lendingclub-2010-2012.json").read_bytes())
    por_anio = {2010: "desarrollo", 2011: "validacion", 2012: "evaluacion_retrospectiva"}
    lotes = []
    columnas = list(dict.fromkeys(["id", "issue_d", "loan_status", *CAMPOS, *campos_adicionales]))
    tipos = {c: "string" for c in ("id", "recoveries", "collection_recovery_fee") if c in columnas}
    with abrir_csv_verificado(fuente) as archivo:
        for lote in pd.read_csv(archivo, usecols=columnas,
                                dtype=tipos, chunksize=100_000):
            fechas = pd.to_datetime(lote["issue_d"], format="%b-%Y", errors="coerce")
            seleccion = fechas.dt.year.isin(por_anio)
            parte = lote.loc[seleccion].copy()
            parte["anio_fondeo"] = fechas[seleccion].dt.year.astype(int)
            parte["mes"] = fechas[seleccion].dt.month
            lotes.append(parte)
    datos = pd.concat(lotes, ignore_index=True)
    datos["id"] = datos["id"].str.strip()
    datos["castigado"], revisar = etiquetar(datos["loan_status"])
    if revisar.any() or datos["castigado"].isna().any():
        raise ValueError("Revisar estados inesperados o sin desenlace en las cohortes de referencia.")
    datos["uso"] = datos["anio_fondeo"].map(por_anio)
    if construir_manifiesto(datos, fuente) != ref:
        raise ValueError("La muestra difiere de la referencia de Fase 1.")
    print("Muestra verificada:", ref["sha256_muestra"])
    return datos, ref
