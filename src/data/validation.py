"""Conciliación del extracto de préstamos aceptados de LendingClub."""

import json
from pathlib import Path

import pandas as pd


def conciliar_filas(datos: pd.DataFrame, manifiesto: Path) -> tuple[pd.Series, pd.Series]:
    """Valida el extracto y devuelve los ID normalizados y la máscara de préstamos."""
    esperados = json.loads(manifiesto.read_text(encoding="utf-8-sig"))["controles_de_auditoria"]
    for campo in ("id", "loan_amnt"):
        if campo not in datos:
            raise ValueError(f"Falta la columna obligatoria {campo}.")

    ids = datos["id"].astype("string").str.strip()
    es_prestamo = ids.str.fullmatch(r"[0-9]+", na=False)
    ids_prestamos = ids[es_prestamo]
    unicos = ids_prestamos.nunique()
    repeticiones = len(ids_prestamos) - unicos
    if repeticiones:
        raise ValueError(f"ID de préstamo duplicado. Repeticiones adicionales: {repeticiones}.")

    montos = pd.to_numeric(datos.loc[es_prestamo, "loan_amnt"], errors="coerce")
    sin_monto = int(montos.isna().sum())
    if sin_monto:
        raise ValueError(f"Préstamos con monto ausente o no numérico: {sin_monto}.")

    candidatas = datos.loc[~es_prestamo]
    rotulo_valido = ids[~es_prestamo].str.fullmatch(
        r"Total amount funded in policy code [12]: [0-9]+|Loans that do not meet the credit policy",
        na=False,
    )
    otros_campos = candidatas.drop(columns="id").notna().any(axis=1)
    inesperadas = ~rotulo_valido | otros_campos
    if inesperadas.any():
        indices = inesperadas[inesperadas].index[:5].tolist()
        raise ValueError(
            f"Filas sin ID de préstamo que requieren revisión: {int(inesperadas.sum())}. "
            f"Primeros índices del DataFrame: {indices}."
        )

    observados = {
        "columnas": datos.shape[1],
        "filas_de_datos_leidas": len(datos),
        "prestamos_con_id_numerico_unico": unicos,
        "filas_administrativas": len(candidatas),
    }
    for campo, valor in observados.items():
        esperado = esperados[campo]
        if valor != esperado:
            raise ValueError(f"Control {campo}. Esperado: {esperado}. Observado: {valor}.")
    return ids, es_prestamo
