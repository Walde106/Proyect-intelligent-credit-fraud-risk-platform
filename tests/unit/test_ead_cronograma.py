from datetime import date
from unittest import TestCase

from scripts.check_ead_cronograma import simular


class TestCronogramaEAD(TestCase):
    def setUp(self):
        self.filas = {(f["fecha"], f["escenario"]): f for f in simular()}

    def eads(self, mes, dia):
        return [self.filas[date(2021, mes, dia), e]["ead_segun_pagos"]
                for e in ("puntual", "atraso", "parcial")]

    def test_desembolso_y_primera_cuota(self):
        self.assertEqual(self.eads(1, 1), [10000]*3)
        self.assertEqual(self.eads(2, 1), [10000]*3)
        self.assertEqual(self.eads(2, 2), [7500]*3)

    def test_antes_durante_y_despues_de_segunda_cuota(self):
        self.assertEqual(self.eads(2, 28), [7500]*3)
        self.assertEqual(self.eads(3, 1), [7500]*3)
        self.assertEqual(self.eads(3, 2), [5000, 7500, 6500])
        self.assertEqual(self.filas[date(2021, 3, 2), "parcial"]["exceso_sobre_contrato"], 1500)

    def test_regularizacion_y_cancelacion(self):
        self.assertEqual(self.eads(3, 10), [5000, 7500, 6500])
        self.assertEqual(self.eads(3, 11), [5000]*3)
        self.assertEqual(self.eads(5, 1), [2500]*3)
        self.assertEqual(self.eads(5, 2), [0]*3)
