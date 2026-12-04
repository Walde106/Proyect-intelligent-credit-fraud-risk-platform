"""Integración real en un esquema de prueba independiente para cada caso."""

import os
from datetime import date
from decimal import Decimal
from hashlib import sha256
from unittest import TestCase, skipUnless
from uuid import uuid4

import psycopg
from psycopg import sql

from data.originaciones_sql import cargar, inicializar, seleccionar_esquema
from scripts.check_postgres import conectar

CABECERA = b"id_prestamo,fecha_origen,importe_usd\n"
BASE = CABECERA + b"001,2025-01-15,1250.50\n002,2025-01-16,2750.00\n"


@skipUnless(os.environ.get("ICFRM_PRUEBAS_POSTGRES") == "1", "Requiere PostgreSQL local.")
class TestOriginacionesSQL(TestCase):
    def setUp(self):
        self.esquema = "test_origen_" + uuid4().hex
        with conectar() as conexion:
            inicializar(conexion, self.esquema)
        self.addCleanup(self.limpiar)

    def limpiar(self):
        with conectar() as conexion:
            conexion.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(self.esquema)))

    def cargar_lote(self, clave, contenido):
        with conectar() as conexion:
            return cargar(conexion, clave, contenido, self.esquema)

    def estado(self):
        # Otra sesión observa solamente los datos confirmados.
        with conectar() as conexion:
            seleccionar_esquema(conexion, self.esquema)
            lotes = conexion.execute(
                "SELECT lote_id, fuente_sha256, registrado_en FROM lotes_originacion ORDER BY lote_id"
            ).fetchall()
            filas = conexion.execute(
                "SELECT id_prestamo, lote_id, fecha_origen, importe_usd "
                "FROM originaciones ORDER BY id_prestamo"
            ).fetchall()
        return lotes, filas

    def test_reingesta_conserva_filas_valores_y_lote(self):
        self.assertTrue(self.cargar_lote("A", BASE))
        antes = self.estado()
        lotes, filas = antes
        self.assertEqual([(r[0], r[1]) for r in lotes], [("A", sha256(BASE).hexdigest())])
        self.assertEqual(filas, [
            ("001", "A", date(2025, 1, 15), Decimal("1250.50")),
            ("002", "A", date(2025, 1, 16), Decimal("2750.00")),
        ])
        self.assertFalse(self.cargar_lote("A", BASE))
        self.assertEqual(self.estado(), antes)

    def test_rollback_en_segunda_fila_y_reintento(self):
        self.cargar_lote("A", BASE)
        antes = self.estado()
        primera = b"003,2025-01-17,100.00\n"
        invalido = CABECERA + primera + b"004,2025-01-18,-25.00\n"
        with conectar() as conexion:
            with self.assertRaises(psycopg.errors.CheckViolation):
                cargar(conexion, "B", invalido, self.esquema)
            self.assertEqual(conexion.execute("SELECT 1").fetchone(), (1,))
        self.assertEqual(self.estado(), antes)
        self.assertTrue(self.cargar_lote("B", CABECERA + primera + b"004,2025-01-18,25.00\n"))
        lotes, filas = self.estado()
        self.assertEqual([r[0] for r in lotes], ["A", "B"])
        self.assertEqual([r[0] for r in filas], ["001", "002", "003", "004"])

    def test_rechaza_lote_con_contenido_cambiado(self):
        self.cargar_lote("A", BASE)
        antes = self.estado()
        with self.assertRaisesRegex(ValueError, "otro contenido"):
            self.cargar_lote("A", BASE.replace(b"1250.50", b"999.00"))
        self.assertEqual(self.estado(), antes)

    def test_rechaza_prestamo_duplicado_entre_lotes(self):
        self.cargar_lote("A", BASE)
        antes = self.estado()
        with self.assertRaises(psycopg.errors.UniqueViolation):
            self.cargar_lote("B", CABECERA + b"003,2025-01-17,100.00\n001,2025-01-15,1250.50\n")
        self.assertEqual(self.estado(), antes)
