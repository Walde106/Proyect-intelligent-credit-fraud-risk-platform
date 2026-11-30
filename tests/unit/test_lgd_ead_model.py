from datetime import date, timedelta
from decimal import Decimal as D
from unittest import TestCase

from credit_risk.ead_model import ead_principal
from credit_risk.lgd_model import calcular_lgd


class TestLGDEAD(TestCase):
    inicio = date(2021, 1, 1)
    fin = date(2023, 1, 1)

    def test_principal_al_inicio_del_dia(self):
        pagos = [(self.inicio - timedelta(days=1), D(2000)), (self.inicio, D(500))]
        self.assertEqual(ead_principal(D(10000), date(2020, 1, 1), self.inicio, pagos), 8000)

    def test_exceso_de_amortizacion(self):
        with self.assertRaises(ValueError):
            ead_principal(D(10), date(2020, 1, 1), self.inicio, [(date(2020, 2, 1), D(11))])

    def test_referencia(self):
        flujos = [(date(2022, 1, 1), D(1210), D(110)), (self.fin, D(1331), D(121))]
        r = calcular_lgd(D(8000), self.inicio, self.fin, D(".10"), flujos, cerrado=True)
        self.assertEqual((r.vp_neto_al_default, r.perdida_a_corte, r.lgd_final), (2000, 6000, D(".75")))

    def test_expediente_abierto_excluye_flujo_futuro(self):
        r = calcular_lgd(D(100), self.inicio, self.inicio, D(".1"),
                         [(self.fin, D(100), D(0))], cerrado=False)
        self.assertEqual(r.vp_neto_al_default, 0)
        self.assertIsNone(r.lgd_final)

    def test_conserva_perdida_superior_a_la_exposicion(self):
        r = calcular_lgd(D(100), self.inicio, self.fin, D(0),
                         [(self.inicio, D(0), D(10))], cerrado=True)
        self.assertEqual(r.lgd_final, D("1.10"))

    def test_rechaza_ead_cero(self):
        with self.assertRaises(ValueError):
            calcular_lgd(D(0), self.inicio, self.fin, D(0), [], cerrado=True)
