from dataclasses import replace
from datetime import date
from decimal import Decimal
from unittest import TestCase

from ifrs9.reconciliation import (
    Grupo,
    Movimiento,
    Posicion,
    conciliar,
    importe_contable,
)

D = Decimal
INICIO = date(2025, 11, 30)
FIN = date(2025, 12, 31)
G1, G2, G3 = (Grupo("Consumo", "USD", n) for n in (1, 2, 3))
A1, A2 = Posicion("A", G1), Posicion("A", G2)
B1, C2, D3, E1 = Posicion("B", G1), Posicion("C", G2), Posicion("D", G3), Posicion("E", G1)
APERTURA = {A1: D("40"), B1: D("60"), C2: D("40"), D3: D("60")}
CIERRE = {A2: D("55"), B1: D("55"), C2: D("40"), D3: D("40"), E1: D("15")}
MAYOR_INICIAL = {G1: D("100"), G2: D("40"), G3: D("60")}
MAYOR_FINAL = {G1: D("70"), G2: D("95"), G3: D("40")}
MOVS = (
    Movimiento("A-01", FIN, A1, "traspaso_etapa", D("40"), 2),
    Movimiento("A-02", FIN, A2, "efecto_etapa", D("12")),
    Movimiento("A-03", FIN, A2, "escenario", D("3")),
    Movimiento("B-01", FIN, B1, "datos", D("-5")),
    Movimiento("D-01", FIN, D3, "castigo", D("-20")),
    Movimiento("E-01", FIN, E1, "alta", D("15")),
)


def ejecutar(movs=MOVS, cierre=CIERRE, inicial=MAYOR_INICIAL, final=MAYOR_FINAL):
    return conciliar(INICIO, FIN, APERTURA, cierre, movs, inicial, final)


class TestConciliacion(TestCase):
    def test_cuadra_con_mayor_independiente(self):
        r = ejecutar()
        self.assertTrue(r.cuadra)
        self.assertEqual([f.cierre_calculado for f in r.filas.values()], [70, 95, 40])
        self.assertEqual(r.filas[G1].movimientos["traspaso_etapa"], -40)
        self.assertEqual(r.filas[G2].movimientos["traspaso_etapa"], 40)

    def test_orden_de_lineas(self):
        self.assertEqual(ejecutar(), ejecutar(tuple(reversed(MOVS))))

    def test_diferencias_compensadas_dentro_de_una_etapa(self):
        r = ejecutar(cierre={**CIERRE, B1: D("54"), E1: D("16")})
        self.assertFalse(r.cuadra)
        self.assertEqual(r.diferencias_prestamo, {B1: D("1"), E1: D("-1")})

    def test_diferencias_compensadas_en_mayor(self):
        r = ejecutar(final={**MAYOR_FINAL, G1: D("71"), G2: D("94")})
        self.assertFalse(r.cuadra)
        self.assertEqual(r.diferencias_prestamo, {})

    def test_ausencia_de_saldo_en_mayor(self):
        self.assertFalse(ejecutar(inicial={G1: D("100"), G2: D("40")}).cuadra)

    def test_corte_y_duplicado(self):
        for mov in (replace(MOVS[0], fecha=INICIO), replace(MOVS[0], fecha=date(2026, 1, 1))):
            with self.subTest(mov=mov), self.assertRaisesRegex(ValueError, "período"):
                ejecutar((mov, *MOVS[1:]))
        with self.assertRaisesRegex(ValueError, "duplicada"):
            ejecutar((*MOVS, MOVS[0]))

    def test_moneda_separada(self):
        euros = Grupo("Consumo", "EUR", 1)
        r = ejecutar(final={**MAYOR_FINAL, euros: D("70"), G1: D("0")})
        self.assertFalse(r.cuadra)
        self.assertIn(euros, r.filas)

    def test_baja_y_saldo_cero(self):
        baja = Movimiento("C-01", FIN, C2, "baja", D("-40"))
        cierre = {p: v for p, v in CIERRE.items() if p != C2}
        r = ejecutar((*MOVS, baja), cierre, final={**MAYOR_FINAL, G2: D("55")})
        self.assertTrue(r.cuadra)

    def test_redondeo_contable_individual(self):
        self.assertEqual(importe_contable(18.584), D("18.58"))
        self.assertEqual(importe_contable(D("18.585")), D("18.59"))
        with self.assertRaisesRegex(ValueError, "centavos"):
            ejecutar(cierre={**CIERRE, B1: D("55.001")})
