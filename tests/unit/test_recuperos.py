from decimal import Decimal as D
from unittest import TestCase

import pandas as pd

from credit_risk.recuperos import resumir_recuperos


class TestRecuperos(TestCase):
    def setUp(self):
        self.datos = pd.DataFrame({
            "id": ["1", "2", "3", "4"], "castigado": [1, 1, 1, 0],
            "anio_fondeo": [2010, 2010, 2011, 2011],
            "recoveries": ["10.00", "0", "3.52", "100"],
            "collection_recovery_fee": ["0.12345", "0", "4", "0"],
        })

    def test_importes_por_cohorte_y_total(self):
        r = resumir_recuperos(self.datos).set_index("cohorte")
        self.assertEqual(r.loc["2010", "recupero_neto"], D("9.87655"))
        self.assertEqual(r.loc["2011", "recupero_neto"], D("-0.48"))
        self.assertEqual(r.loc["Total"].tolist(), [3, D("13.52"), D("4.12345"), D("9.39655")])

    def test_falta_de_dato_detiene_el_calculo(self):
        for valor in (None, "error", "Infinity", pd.NA):
            self.datos.loc[1, "recoveries"] = valor
            with self.assertRaises(ValueError):
                resumir_recuperos(self.datos)
