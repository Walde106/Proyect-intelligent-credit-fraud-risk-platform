import unittest

import numpy as np
import pandas as pd

from credit_risk.features import CATEGORICAS, NUMERICAS
from credit_risk.pd_model import ajustar
from governance.explainability import explicar_scorecard


class TestScorecardExplanation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        x = pd.DataFrame({c: np.arange(40) for c in NUMERICAS})
        for campo in CATEGORICAS:
            x[campo] = ["A", "B"] * 20
        cls.model = ajustar(x, pd.Series([0, 1] * 20))
        cls.ref = x.set_axis([f"demo-{i}" for i in range(len(x))])

    def explain(self, case, ref):
        return explicar_scorecard(self.model, case, ref, version_modelo="demo-1",
                                  version_referencia="ref-demo-1")

    def test_reconstruction(self):
        result = self.explain(self.ref.iloc[[0]], self.ref)
        self.assertAlmostEqual(result["probabilidad_reconstruida"], result["probabilidad_scorecard"])
        self.assertEqual(len(result["aportes"]), 8)
        self.assertTrue(any(abs(value) > 0 for value in result["aportes"].values()))

    def test_identical_case_and_reference(self):
        row = self.ref.iloc[[1]]
        self.assertEqual(set(self.explain(row, row)["aportes"].values()), {0.0})

    def test_fingerprint_order_and_membership(self):
        row = self.ref.iloc[[0]]
        def digest(ref):
            return self.explain(row, ref)["sha256_referencia_woe"]
        self.assertEqual(digest(self.ref), digest(self.ref.iloc[::-1]))
        self.assertNotEqual(digest(self.ref), digest(self.ref.iloc[1:]))

    def test_duplicate_ids(self):
        with self.assertRaises(ValueError):
            self.explain(self.ref.iloc[[0]], self.ref.iloc[[0, 0]])

    def test_missing_feature(self):
        with self.assertRaises(ValueError):
            self.explain(self.ref.iloc[[0]].drop(columns=["term"]), self.ref)

    def test_empty_reference(self):
        with self.assertRaises(ValueError):
            self.explain(self.ref.iloc[[0]], self.ref.iloc[:0])
