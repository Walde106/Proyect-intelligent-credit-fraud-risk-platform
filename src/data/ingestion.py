"""Lectura de archivos de datos identificados por un manifiesto versionado."""

import hashlib
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO


@contextmanager
def abrir_csv_verificado(manifiesto: Path) -> Iterator[BinaryIO]:
    """Comprueba los bytes y el SHA-256, y entrega el archivo abierto desde el inicio."""
    fuente = json.loads(manifiesto.read_text(encoding="utf-8-sig"))["archivo"]
    variable = fuente["variable_directorio"]
    directorio = os.environ.get(variable)
    if not directorio:
        raise ValueError(f"Definí {variable} con la ruta de la carpeta Datasets.")

    ruta = Path(directorio) / fuente["ruta_relativa"]
    with ruta.open("rb") as archivo:
        tamano = os.fstat(archivo.fileno()).st_size
        if tamano != fuente["bytes"]:
            raise ValueError(
                f"Tamaño distinto para {ruta.name}. "
                f"Esperado: {fuente['bytes']} bytes. Observado: {tamano} bytes."
            )
        huella = hashlib.file_digest(archivo, "sha256").hexdigest()
        if huella != fuente["sha256"]:
            raise ValueError(
                f"SHA-256 distinto para {ruta.name}. "
                f"Esperado: {fuente['sha256']}. Observado: {huella}."
            )
        archivo.seek(0)
        yield archivo
