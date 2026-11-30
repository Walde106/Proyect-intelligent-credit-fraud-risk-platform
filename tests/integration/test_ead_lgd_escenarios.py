from decimal import Decimal
from unittest import TestCase

from scripts.check_ead_cronograma import severidad_por_escenario, simular


class TestIntegracionEADLGD(TestCase):
    def test_mismos_recuperos_sobre_exposiciones_distintas(self):
        filas = severidad_por_escenario(simular())
        esperados = {"puntual": (5000, 3000), "atraso": (7500, 5500), "parcial": (6500, 4500)}
        for fila in filas:
            ead, perdida = esperados[fila["escenario"]]
            with self.subTest(escenario=fila["escenario"]):
                self.assertEqual(fila["ead"], ead)
                self.assertEqual(fila["vp_recuperos"], 2000)
                self.assertEqual(fila["perdida"], perdida)
                self.assertEqual(fila["lgd"], Decimal(perdida) / ead)

    def test_exige_tres_escenarios_en_fecha_de_default(self):
        with self.assertRaises(ValueError):
            severidad_por_escenario([r for r in simular() if r["escenario"] != "atraso"])
