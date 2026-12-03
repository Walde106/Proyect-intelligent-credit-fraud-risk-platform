from unittest import TestCase

import pandas as pd

from governance.fairness import auditar_grupos


class TestFairness(TestCase):
    def setUp(self):
        self.df = pd.DataFrame(dict(grupo=["36 months"]*4, mes=["2012-01"]*4,
                                    p=[0.10, 0.15, 0.20, 0.05], y=[0, 0, 1, 1]))

    def test_regla_y_denominadores(self):
        grupo = auditar_grupos(self.df)["36 months"]
        for nombre in ("seleccion", "fpr", "fnr"):
            self.assertEqual(grupo["metricas"][nombre]["estimacion"], 0.5)
        self.assertEqual(grupo["metricas"]["fpr"]["denominador"], 2)
        self.assertAlmostEqual(grupo["metricas"]["brecha_calibracion"]["estimacion"], -0.375)
        self.assertIsNone(grupo["metricas"]["seleccion"]["ic95"])

    def test_sin_castigos(self):
        self.df["y"] = 0
        fnr = auditar_grupos(self.df)["36 months"]["metricas"]["fnr"]
        self.assertIsNone(fnr["estimacion"])
        self.assertIsNone(fnr["ic95"])

    def test_cobertura_faltantes(self):
        self.df.loc[0, "grupo"] = None
        grupos = auditar_grupos(self.df)
        self.assertEqual(grupos["(sin dato)"]["n"], 1)
        self.assertEqual(sum(g["n"] for g in grupos.values()), 4)

    def test_intervalos_reproducibles(self):
        df = pd.concat([self.df.assign(mes=f"2012-{i:02d}", p=0.25 if i%2 else 0.10)
                        for i in range(1, 13)], ignore_index=True)
        metrica = auditar_grupos(df)["36 months"]["metricas"]["seleccion"]
        self.assertLess(metrica["ic95"][0], metrica["estimacion"])
        self.assertGreater(metrica["ic95"][1], metrica["estimacion"])
        self.assertEqual(auditar_grupos(df.iloc[::-1])["36 months"]["metricas"]["seleccion"], metrica)

    def test_ids_duplicados(self):
        with self.assertRaises(ValueError):
            auditar_grupos(pd.concat([self.df, self.df]))

    def test_probabilidad_invalida(self):
        with self.assertRaises(ValueError):
            auditar_grupos(self.df.assign(p=float("nan")))
