from unittest import TestCase

import numpy as np
import pandas as pd

from credit_risk.features import CATEGORICAS, NUMERICAS
from credit_risk.pd_model import ajustar
from governance.drift import comparar_distribuciones, desempeno_retro, monitorear


class TestDrift(TestCase):
    @classmethod
    def setUpClass(cls):
        df = pd.DataFrame({campo: np.arange(40, dtype=float) for campo in NUMERICAS})
        for campo in CATEGORICAS:
            df[campo] = ["A", "B"] * 20
        df["loan_status"] = ["Fully Paid", "Charged Off"] * 20
        cls.base = df
        cls.modelo = ajustar(df, pd.Series([0, 1] * 20))

    def test_nivel_nuevo(self):
        d = comparar_distribuciones(pd.Series(["A", "A"]), pd.Series(["A", "B"]))
        self.assertEqual(d["distancia_tv"], 0.5)
        self.assertEqual(d["proporciones"]["B"]["referencia"], 0)

    def test_distribucion_invariante(self):
        r = monitorear(self.modelo, self.base, self.base.iloc[::-1])
        self.assertEqual(r["mezcla_plazo"]["distancia_tv"], 0)
        self.assertEqual(r["variables"]["annual_inc"]["delta_faltantes"], 0)
        self.assertFalse(any(a["tipo"] == "aumento_brier" for a in r["alertas"]))

    def test_faltantes_y_limite_inclusivo(self):
        actual = self.base.copy()
        actual.loc[:1, "annual_inc"] = np.nan
        r = monitorear(self.modelo, self.base, actual)
        alerta = next(a for a in r["alertas"] if a["tipo"] == "faltantes")
        self.assertEqual(alerta["valor"], 0.05)
        self.assertEqual(alerta["responsable"], "Datos")

    def test_mezcla_y_desempeno_pendiente(self):
        actual = self.base.assign(term="A", loan_status="Current")
        r = monitorear(self.modelo, self.base, actual)
        self.assertEqual(r["desempeno_periodo"]["cobertura"], 0)
        self.assertIsNone(r["desempeno_periodo"]["metricas"])
        self.assertTrue(any(a["tipo"] == "mezcla_plazo" for a in r["alertas"]))

    def test_cobertura_parcial(self):
        actual = self.base.copy()
        actual.loc[0, "loan_status"] = "Current"
        r = desempeno_retro(self.modelo, actual)
        self.assertEqual(r["con_desenlace"], 39)
        self.assertIsNone(r["metricas"])

    def test_estado_desconocido(self):
        with self.assertRaises(ValueError):
            desempeno_retro(self.modelo, self.base.assign(loan_status="otro"))

    def test_vacio(self):
        with self.assertRaises(ValueError):
            comparar_distribuciones(pd.Series([], dtype=str), pd.Series(["A"]))
