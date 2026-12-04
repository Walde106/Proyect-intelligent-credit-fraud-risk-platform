"""Ingesta de lotes pequeños de originaciones en USD, identificados por el SHA-256 del CSV."""

import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path

from psycopg import sql

ESQUEMA = "icfrm_originacion"
CAMPOS = ["id_prestamo", "fecha_origen", "importe_usd"]
DDL = Path(__file__).resolve().parents[2] / "database" / "schema.sql"


def seleccionar_esquema(conexion, esquema):
    conexion.execute(sql.SQL("SET LOCAL search_path TO {}").format(sql.Identifier(esquema)))


def inicializar(conexion, esquema=ESQUEMA):
    with conexion.transaction():
        conexion.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (esquema,))
        conexion.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(esquema)))
        seleccionar_esquema(conexion, esquema)
        conexion.execute(DDL.read_text(encoding="utf-8"))


def cargar(conexion, lote_id, contenido, esquema=ESQUEMA):
    """Devuelve True al insertar, False al repetir el mismo lote y los mismos bytes."""
    huella = sha256(contenido).hexdigest()
    with conexion.transaction():
        seleccionar_esquema(conexion, esquema)
        creado = conexion.execute(
            "INSERT INTO lotes_originacion (lote_id, fuente_sha256) VALUES (%s, %s) "
            "ON CONFLICT (lote_id) DO NOTHING RETURNING lote_id",
            (lote_id, huella),
        ).fetchone()
        if creado is None:
            existente = conexion.execute(
                "SELECT fuente_sha256 FROM lotes_originacion WHERE lote_id = %s", (lote_id,)
            ).fetchone()
            if existente != (huella,):
                raise ValueError("Ya existe un lote con ese identificador y otro contenido.")
            return False

        lector = csv.reader(io.StringIO(contenido.decode("utf-8-sig"), newline=""), strict=True)
        if next(lector, None) != CAMPOS:
            raise ValueError(f"Cabecera esperada: {','.join(CAMPOS)}")
        cantidad = 0
        for fila in lector:
            try:
                identificador, fecha, valor = fila
                origen = date.fromisoformat(fecha)
                importe = Decimal(valor)
                if not importe.is_finite() or importe != importe.quantize(Decimal("0.01")):
                    raise ValueError("El importe debe ser finito y expresable en centavos.")
            except (ValueError, InvalidOperation) as error:
                raise ValueError(f"Fila CSV inválida en la línea {lector.line_num}: {error}") from error
            conexion.execute(
                "INSERT INTO originaciones (id_prestamo, lote_id, fecha_origen, importe_usd) "
                "VALUES (%s, %s, %s, %s)", (identificador, lote_id, origen, importe),
            )
            cantidad += 1
        if not cantidad:
            raise ValueError("El lote debe contener al menos una originación.")
    return True
