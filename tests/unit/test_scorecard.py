import pickle
from unittest import TestCase

import numpy as np
import pandas as pd

from credit_risk.features import CATEGORICAS, NUMERICAS
from credit_risk.pd_model import ajustar, predecir
from credit_risk.target import ABIERTOS, ETIQUETAS, etiquetar
from credit_risk.woe import grupos, transformar


class TestScorecard(TestCase):
    def test_estados(self):
        etiquetas, revisar = etiquetar(pd.Series([*ETIQUETAS, *ABIERTOS, "", None, "nuevo"]))
        self.assertEqual(etiquetas.iloc[:4].tolist(), [0, 1, 0, 1])
        self.assertTrue(etiquetas.iloc[4:].isna().all())
        self.assertEqual(revisar.sum(), 3)
        self.assertTrue(revisar.iloc[-3:].all())

    def test_limite_inclusivo(self):
        bins = grupos(pd.Series([1., 2., 2.01, np.nan]), {"cortes": [2.]})
        self.assertEqual(bins.tolist(), ["0", "0", "1", "ausente"])

    def test_artefacto_y_niveles_futuros(self):
        x = pd.DataFrame({c: np.arange(20) for c in NUMERICAS})
        for campo in CATEGORICAS:
            x[campo] = ["A", "B"] * 10
        artifact = ajustar(x, pd.Series([0, 1]*10))
        x.loc[0, "term"] = "nuevo"
        self.assertEqual(transformar(x, artifact[0]).loc[0, "term"], 0.)
        np.testing.assert_array_equal(predecir(artifact, x), predecir(pickle.loads(pickle.dumps(artifact)), x))
