import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import pandas as pd

from data.sample_manifest import construir_manifiesto, guardar_manifiesto


class TestManifiestoMuestra(TestCase):
    def setUp(self):
        carpeta = Path(self.enterContext(TemporaryDirectory()))
        self.fuente = carpeta / "fuente.json"
        self.fuente.write_text(json.dumps({"archivo": {
            "sha256": "a" * 64, "ruta_relativa": "creditos.csv"
        }}), encoding="utf-8")
        self.salida = carpeta / "processed" / "actual.json"
        self.ref = carpeta / "referencia.json"
        self.filas = pd.DataFrame({
            "id": ["02", "10", "03"], "anio_fondeo": [2010, 2010, 2011],
            "castigado": [0, 1, 0], "uso": ["desarrollo", "desarrollo", "validacion"],
        })

    def test_orden_independiente_y_conteos(self):
        actual = construir_manifiesto(self.filas, self.fuente)
        self.assertEqual(actual, construir_manifiesto(self.filas.iloc[::-1], self.fuente))
        self.assertEqual([c["prestamos"] for c in actual["cohortes"]], [2, 1])
        self.assertEqual(actual["castigos"], 1)

    def test_intercambio_de_etiquetas_con_totales_identicos(self):
        actual = construir_manifiesto(self.filas, self.fuente)
        self.filas["castigado"] = [1, 0, 0]
        nuevo = construir_manifiesto(self.filas, self.fuente)
        self.assertEqual(actual["cohortes"], nuevo["cohortes"])
        self.assertNotEqual(actual["sha256_muestra"], nuevo["sha256_muestra"])

    def test_cambios_de_id_y_particion(self):
        original = construir_manifiesto(self.filas, self.fuente)["sha256_muestra"]
        for campo, valor in [("id", "2"), ("uso", "validacion"), ("anio_fondeo", 2011)]:
            with self.subTest(campo=campo):
                copia = self.filas.copy()
                copia.loc[0, campo] = valor
                self.assertNotEqual(construir_manifiesto(copia, self.fuente)["sha256_muestra"], original)

    def test_escritura_y_comparacion_con_referencia(self):
        actual = construir_manifiesto(self.filas, self.fuente)
        guardar_manifiesto(actual, self.salida, self.ref)
        self.ref.write_bytes(self.salida.read_bytes())
        guardar_manifiesto(actual, self.salida, self.ref)
        with self.assertRaisesRegex(ValueError, "difiere"):
            guardar_manifiesto({**actual, "castigos": 2}, self.salida, self.ref)
        self.assertEqual(self.ref.read_bytes(), self.salida.read_bytes())
