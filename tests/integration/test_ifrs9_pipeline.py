from decimal import Decimal
from unittest import TestCase

from ifrs9.cierre_sintetico import ejecutar_cierre


class TestCierreIntegrado(TestCase):
    def test_expedientes_y_total_del_mayor(self):
        r = ejecutar_cierre()
        self.assertEqual([r.cierre[p].decision.etapa for p in "ABC"], [1, 2, 3])
        self.assertIn("presuncion_mora_superior_30", r.cierre["B"].decision.motivos)
        self.assertEqual(sum(v.saldo for v in r.cierre.values()), Decimal("488.96"))
        self.assertTrue(r.conciliacion.cuadra)
        self.assertEqual(r.conciliacion.diferencias_prestamo, {})

    def test_atribucion_de_la_migracion(self):
        r = ejecutar_cierre()
        self.assertEqual(r.apertura["B"].saldo, Decimal("8.00"))
        self.assertEqual(r.cierre_pesos_iniciales["B"].saldo, Decimal("47.20"))
        self.assertEqual(r.cierre["B"].saldo, Decimal("49.47"))
        causas = {m.causa: m.importe for m in r.movimientos if m.posicion.prestamo == "B"}
        self.assertEqual(causas, {
            "traspaso_etapa": Decimal("8.00"),
            "efecto_etapa": Decimal("39.20"),
            "escenario": Decimal("2.27"),
        })

    def test_pesos_y_flujos_del_prestamo_deteriorado(self):
        r = ejecutar_cierre()
        self.assertEqual(r.cierre["C"].por_escenario, {
            "favorable": 350.0, "base": 400.0, "adverso": 550.0,
        })
        self.assertEqual(r.cierre["C"].saldo, Decimal("420.00"))
        self.assertEqual(r.cierre["A"].saldo, Decimal("19.49"))
