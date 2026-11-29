import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from data.ingestion import abrir_csv_verificado


class TestIntegridadFuente(TestCase):
    def setUp(self):
        raiz = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"ICFRM_FUENTE": str(raiz)}))
        self.ruta = raiz / "Créditos" / "prestamos.csv"
        self.ruta.parent.mkdir()
        self.original = b"id,monto\r\n01,200\r\n"
        self.ruta.write_bytes(self.original)
        self.manifiesto = raiz / "fuente.json"
        archivo = {
            "variable_directorio": "ICFRM_FUENTE",
            "ruta_relativa": "Créditos/prestamos.csv",
            "bytes": len(self.original),
            "sha256": hashlib.sha256(self.original).hexdigest(),
        }
        self.manifiesto.write_text(json.dumps({"archivo": archivo}), encoding="utf-8")

    def test_entrega_el_csv_completo_desde_el_primer_byte(self):
        with abrir_csv_verificado(self.manifiesto) as archivo:
            self.assertEqual(archivo.read(), self.original)

    def test_rechaza_un_archivo_truncado(self):
        self.ruta.write_bytes(self.original[:-1])
        with (
            self.assertRaisesRegex(ValueError, "Tamaño distinto"),
            abrir_csv_verificado(self.manifiesto),
        ):
            self.fail("Se entregó el archivo truncado al lector.")

    def test_rechaza_un_cambio_del_mismo_tamano(self):
        self.ruta.write_bytes(self.original.replace(b"200", b"900"))
        with (
            self.assertRaisesRegex(ValueError, "SHA-256 distinto"),
            abrir_csv_verificado(self.manifiesto),
        ):
            self.fail("Se entregó el archivo modificado al lector.")
