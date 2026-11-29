import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import pandas as pd

from data.validation import conciliar_filas


class TestConciliacion(TestCase):
    def setUp(self):
        self.datos = pd.DataFrame(
            [
                (" 001 ", 500, "Fully Paid"),
                ("Total amount funded in policy code 1: 500", None, None),
                ("2", 300, "Charged Off"),
                ("Total amount funded in policy code 2: 0", None, None),
                ("Loans that do not meet the credit policy", None, None),
            ],
            columns=["id", "loan_amnt", "loan_status"],
            index=[10, 23, 51, 62, 70],
        )
        carpeta = Path(self.enterContext(TemporaryDirectory()))
        self.manifiesto = carpeta / "fuente.json"
        self.controles = {
            "columnas": 3,
            "filas_de_datos_leidas": 5,
            "prestamos_con_id_numerico_unico": 2,
            "filas_administrativas": 3,
        }
        self.guardar_controles(self.controles)

    def guardar_controles(self, controles):
        self.manifiesto.write_text(
            json.dumps({"controles_de_auditoria": controles}), encoding="utf-8"
        )

    def test_concilia_y_conserva_indices_e_identificadores(self):
        ids, mascara = conciliar_filas(self.datos, self.manifiesto)
        self.assertEqual(ids[mascara].to_dict(), {10: "001", 51: "2"})
        self.assertEqual(mascara[~mascara].index.tolist(), [23, 62, 70])

    def test_rechaza_id_duplicado_tras_quitar_espacios(self):
        self.datos.loc[51, "id"] = "001"
        with self.assertRaisesRegex(ValueError, "duplicado"):
            conciliar_filas(self.datos, self.manifiesto)

    def test_rechaza_prestamo_sin_monto(self):
        self.datos.loc[10, "loan_amnt"] = None
        with self.assertRaisesRegex(ValueError, "monto ausente"):
            conciliar_filas(self.datos, self.manifiesto)

    def test_rechaza_rotulos_desconocidos_aunque_cuadren_los_totales(self):
        for rotulo in (None, "Loans summary", "Total amount funded in policy code 3: 500"):
            with self.subTest(rotulo=rotulo):
                self.datos.loc[23, "id"] = rotulo
                with self.assertRaisesRegex(ValueError, r"requieren revisión.*\[23\]"):
                    conciliar_filas(self.datos, self.manifiesto)

    def test_rechaza_rotulo_con_otro_campo_informado(self):
        self.datos.loc[70, "loan_status"] = "Fully Paid"
        with self.assertRaisesRegex(ValueError, r"requieren revisión.*\[70\]"):
            conciliar_filas(self.datos, self.manifiesto)

    def test_compara_cada_conteo_con_el_manifiesto(self):
        for campo, valor in self.controles.items():
            with self.subTest(campo=campo):
                self.guardar_controles({**self.controles, campo: valor + 1})
                with self.assertRaisesRegex(ValueError, campo):
                    conciliar_filas(self.datos, self.manifiesto)
