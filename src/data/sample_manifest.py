"""Manifiesto reproducible de las particiones de crédito."""

import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd


def construir_manifiesto(particiones: pd.DataFrame, fuente: Path) -> dict:
    archivo = json.loads(fuente.read_text(encoding="utf-8-sig"))["archivo"]
    campos = ["id", "anio_fondeo", "castigado", "uso"]
    filas = particiones[campos].sort_values("id")
    if filas.isna().any().any() or not filas["id"].is_unique:
        raise ValueError("Hay datos ausentes o ID repetidos en las particiones.")
    if not filas["castigado"].isin([0, 1]).all():
        raise ValueError("La etiqueta castigado debe ser binaria.")
    huella = hashlib.sha256()
    for identificador, anio, etiqueta, uso in filas.itertuples(index=False, name=None):
        linea = json.dumps([identificador, int(anio), int(etiqueta), uso],
                           ensure_ascii=False, separators=(",", ":"))
        huella.update((linea + "\n").encode("utf-8"))

    cohortes = [
        {"anio_fondeo": int(anio), "uso": uso, "prestamos": len(grupo),
         "castigos": int(grupo["castigado"].sum())}
        for (anio, uso), grupo in filas.groupby(["anio_fondeo", "uso"], sort=True)
    ]
    return {
        "version": 1,
        "fuente": {"ruta_relativa": archivo["ruta_relativa"], "sha256": archivo["sha256"]},
        "campos": campos,
        "codificacion": "Arrays JSON compactos en UTF-8, un LF por fila, orden por ID textual.",
        "sha256_muestra": huella.hexdigest(),
        "prestamos": len(filas),
        "castigos": int(filas["castigado"].sum()),
        "cohortes": cohortes,
    }


def guardar_manifiesto(actual: dict, salida: Path, referencia: Path) -> None:
    if referencia.exists() and actual != json.loads(referencia.read_text(encoding="utf-8-sig")):
        raise ValueError("La muestra difiere del manifiesto de referencia versionado.")
    salida.parent.mkdir(parents=True, exist_ok=True)
    contenido = json.dumps(actual, ensure_ascii=False, indent=2) + "\n"
    with NamedTemporaryFile(dir=salida.parent, delete=False) as temporal:
        ruta_temporal = Path(temporal.name)
    try:
        ruta_temporal.write_bytes(contenido.encode("utf-8"))
        ruta_temporal.replace(salida)
    finally:
        ruta_temporal.unlink(missing_ok=True)
