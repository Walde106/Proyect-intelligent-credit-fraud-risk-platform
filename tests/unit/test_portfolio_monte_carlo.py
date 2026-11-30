from dataclasses import replace
from math import sqrt
from unittest import TestCase

import numpy as np

from portfolio_risk.monte_carlo import Exposicion, simular_perdidas

A = Exposicion("A", 0.02, 10_000, 0.40, 0.20)
B = Exposicion("B", 0.05, 8_000, 0.50, 0.20)
C = Exposicion("C", 0.10, 5_000, 0.60, 0.20)
CARTERA = (A, B, C)


class TestMonteCarlo(TestCase):
    def test_el_y_media_independientes(self):
        r = simular_perdidas(CARTERA, factor_comun=False)
        self.assertEqual(r.el_analitica, 580)
        varianza = sum(e.pd_12m * (1 - e.pd_12m) * (e.ead * e.lgd) ** 2 for e in CARTERA)
        self.assertLess(abs(r.media - 580), 4 * sqrt(varianza / len(r.perdidas)))

    def test_el_con_factor_comun(self):
        r = simular_perdidas(CARTERA, factor_comun=True)
        self.assertEqual(r.el_analitica, 580)
        self.assertLess(abs(r.media - 580), 4 * r.error_estandar)

    def test_pd_cero_uno_y_saldo_cero(self):
        exacta = (replace(A, pd_12m=0), replace(B, pd_12m=1), replace(C, ead=0))
        for factor in (True, False):
            r = simular_perdidas(exacta, factor_comun=factor, simulaciones=50)
            self.assertTrue(np.all(r.perdidas == 4000))
            self.assertEqual(r.error_estandar, 0)

    def test_rho_cero_reproduce_independencia(self):
        cartera = tuple(replace(e, rho=0) for e in CARTERA)
        ind = simular_perdidas(cartera, factor_comun=False, simulaciones=500)
        dep = simular_perdidas(cartera, factor_comun=True, simulaciones=500)
        np.testing.assert_array_equal(ind.perdidas, dep.perdidas)

    def test_factor_unico_sin_componente_individual(self):
        cartera = (replace(A, pd_12m=0.5, rho=1), replace(B, pd_12m=0.5, rho=1))
        r = simular_perdidas(cartera, factor_comun=True, simulaciones=500)
        self.assertEqual(set(r.perdidas), {0, 8000})

    def test_orden_y_tamano_de_lote(self):
        a = simular_perdidas(CARTERA, factor_comun=True, simulaciones=503, lote=37)
        b = simular_perdidas(CARTERA[::-1], factor_comun=True, simulaciones=503, lote=128)
        np.testing.assert_array_equal(a.perdidas, b.perdidas)

    def test_rechaza_deudores_duplicados(self):
        with self.assertRaisesRegex(ValueError, "únicos"):
            simular_perdidas((A, A), factor_comun=False)

    def test_rechaza_parametros_invalidos(self):
        for campo, valor in (("pd_12m", 1.01), ("lgd", -0.1), ("ead", float("inf")), ("rho", -1)):
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                replace(A, **{campo: valor})
