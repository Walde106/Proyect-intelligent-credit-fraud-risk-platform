from fractions import Fraction
from itertools import product
from math import prod
from unittest import TestCase

import numpy as np

from portfolio_risk.var_es import medir_cola


class TestCola(TestCase):
    def test_cartera_independiente_exacta(self):
        # Construcción exhaustiva de ocho combinaciones, sin Monte Carlo.
        pd = (Fraction(2, 100), Fraction(5, 100), Fraction(10, 100))
        severidades = (4000, 4000, 3000)
        distribucion = []
        for estado in product((False, True), repeat=3):
            prob = prod(p if d else 1 - p for d, p in zip(estado, pd, strict=True))
            perdida = sum(s for s, d in zip(severidades, estado, strict=True) if d)
            frecuencia = prob * 10_000
            self.assertEqual(frecuencia.denominator, 1)
            distribucion.extend([perdida] * int(frecuencia))
        self.assertEqual(len(distribucion), 10_000)
        self.assertEqual(sum(distribucion) / 10_000, 580)
        for nivel, var, es in ((0.95, 4000, 4494), (0.99, 4000, 6470), (0.999, 7000, 8300)):
            with self.subTest(nivel=nivel):
                r = medir_cola(distribucion, confianza=nivel, el_analitica=580)
                self.assertEqual((r.var, r.es, r.capital_economico), (var, es, var - 580))

    def test_cola_con_fraccion_de_observacion(self):
        r = medir_cola([0, 10, 10, 50], confianza=0.625, el_analitica=17.5)
        self.assertEqual(r.var, 10)
        self.assertAlmostEqual(r.es, (50 + 0.5 * 10) / 1.5)

    def test_rango_decimal_exacto(self):
        r = medir_cola(np.arange(1, 101), confianza=0.56, el_analitica=50.5)
        self.assertEqual(r.var, 56)
        self.assertEqual(r.es, 78.5)

    def test_cola_menor_que_una_observacion(self):
        r = medir_cola([2, 3, 5], confianza=0.99, el_analitica=3)
        self.assertEqual((r.var, r.es), (5, 5))

    def test_muestra_constante(self):
        r = medir_cola([7, 7, 7], confianza=0.95, el_analitica=7)
        self.assertEqual((r.var, r.es, r.capital_economico), (7, 7, 0))

    def test_orden_y_muestra_original(self):
        muestra = np.array([30, 0, 10, 0])
        copia = muestra.copy()
        r = medir_cola(muestra, confianza=0.75, el_analitica=10)
        self.assertEqual(r, medir_cola(muestra[::-1], confianza=0.75, el_analitica=10))
        np.testing.assert_array_equal(muestra, copia)

    def test_entradas_invalidas(self):
        for muestra, nivel, el in (
            ([], 0.99, 0), ([[0]], 0.99, 0), ([-1], 0.99, 0),
            ([np.inf], 0.99, 0), ([np.nan], 0.99, 0), ([0], 1, 0),
            ([0], 0, 0), ([0], 0.99, -1), ([0], 0.99, np.inf),
        ):
            with self.subTest(muestra=muestra, nivel=nivel, el=el), self.assertRaises(ValueError):
                medir_cola(muestra, confianza=nivel, el_analitica=el)
