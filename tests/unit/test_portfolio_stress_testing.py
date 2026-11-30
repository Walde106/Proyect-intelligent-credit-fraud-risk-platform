from dataclasses import replace
from unittest import TestCase

from portfolio_risk.monte_carlo import Exposicion
from portfolio_risk.stress_testing import (
    CONCENTRACION,
    CONJUNTO,
    CORRELACION,
    LGD,
    PD,
    aplicar_escenario,
    evaluar_estres,
)

CARTERA = (
    Exposicion("A", 0.02, 10000, 0.4, 0.2),
    Exposicion("B", 0.05, 8000, 0.5, 0.2),
    Exposicion("C", 0.10, 5000, 0.6, 0.2),
)


class TestEstres(TestCase):
    def test_aislamiento_y_cartera_original(self):
        for shock, campo in ((PD, "pd_12m"), (LGD, "lgd"), (CORRELACION, "rho")):
            modificada = aplicar_escenario(CARTERA, shock)
            for anterior, nueva in zip(CARTERA, modificada, strict=True):
                self.assertNotEqual(getattr(anterior, campo), getattr(nueva, campo))
                self.assertEqual(replace(nueva, **{campo: getattr(anterior, campo)}), anterior)
        self.assertEqual(CARTERA[0], Exposicion("A", 0.02, 10000, 0.4, 0.2))

    def test_concentracion_reasigna_solo_ead(self):
        modificada = aplicar_escenario(CARTERA, CONCENTRACION)
        self.assertEqual([e.ead for e in modificada], [3000, 8000, 12000])
        for original, nueva in zip(CARTERA, modificada, strict=True):
            self.assertEqual(replace(nueva, ead=original.ead), original)

    def test_conjunto_una_vez_por_parametro(self):
        a, b, c = aplicar_escenario(CARTERA, CONJUNTO)
        self.assertEqual((a.ead, b.ead, c.ead), (3000, 8000, 12000))
        self.assertAlmostEqual(c.pd_12m, 0.15)
        self.assertAlmostEqual(c.lgd, 0.70)
        self.assertAlmostEqual(c.rho, 0.40)

    def test_controles_analiticos(self):
        filas = evaluar_estres(CARTERA, simulaciones=2000)
        self.assertEqual(len(filas), 6)
        for fila, el in zip(filas, (580, 870, 690, 944, 580, 1665), strict=True):
            self.assertAlmostEqual(fila.el_analitica, el)
            self.assertEqual(fila.ead_total, 23000)
            self.assertAlmostEqual(fila.cola.capital_economico, fila.cola.var - el)
        self.assertAlmostEqual(filas[0].hhi_ead, 189 / 529)
        self.assertAlmostEqual(filas[3].hhi_ead, 217 / 529)

    def test_orden_y_reproducibilidad(self):
        self.assertEqual(
            evaluar_estres(CARTERA, simulaciones=500),
            evaluar_estres(CARTERA[::-1], simulaciones=500),
        )

    def test_rechaza_transferencia_no_financiada(self):
        with self.assertRaisesRegex(ValueError, "EAD de A"):
            aplicar_escenario(CARTERA, replace(CONCENTRACION, transferencia_a_c=10001))
        with self.assertRaisesRegex(ValueError, "A y C"):
            aplicar_escenario(CARTERA[:2], CONCENTRACION)

    def test_pd_fuera_de_rango(self):
        with self.assertRaisesRegex(ValueError, "pd_12m"):
            aplicar_escenario(CARTERA, replace(PD, factor_pd=11))
