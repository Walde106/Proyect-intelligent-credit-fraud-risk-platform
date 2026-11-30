from unittest import TestCase
from unittest.mock import patch

import numpy as np

from portfolio_risk.informe_cartera import (
    CARTERA_DEMO,
    SEGMENTOS_DEMO,
    aportes_segmentos,
)
from portfolio_risk.monte_carlo import Simulacion, simular_perdidas
from portfolio_risk.var_es import medir_cola


class TestInformeCartera(TestCase):
    def test_segmentos_concilian_con_la_cartera(self):
        opciones = dict(factor_comun=True, simulaciones=2000, semilla=42)
        total = simular_perdidas(CARTERA_DEMO, **opciones)
        cola = medir_cola(total.perdidas, confianza=0.99, el_analitica=total.el_analitica)
        filas = aportes_segmentos(CARTERA_DEMO, SEGMENTOS_DEMO, **opciones)
        self.assertEqual([f.el_analitica for f in filas], [280, 300])
        self.assertEqual(sum(f.ead for f in filas), 23000)
        self.assertAlmostEqual(sum(f.media_simulada for f in filas), total.media)
        self.assertAlmostEqual(sum(f.aporte_es for f in filas), cola.es)

    def test_un_segmento_es_toda_la_cola(self):
        opciones = dict(factor_comun=False, simulaciones=1001, semilla=7)
        total = simular_perdidas(CARTERA_DEMO, **opciones)
        cola = medir_cola(total.perdidas, confianza=0.975, el_analitica=580)
        nombres = dict.fromkeys(SEGMENTOS_DEMO, "Cartera")
        fila, = aportes_segmentos(CARTERA_DEMO, nombres, confianza=0.975, **opciones)
        self.assertAlmostEqual(fila.aporte_es, cola.es)

    def test_empates_se_reparten_entre_todas_las_trayectorias(self):
        # En el nivel elegido el VaR es cero. Las pérdidas positivas reciben
        # peso pleno y los empates a cero no aportan pérdida de ningún segmento.
        opciones = dict(factor_comun=True, simulaciones=2000, semilla=42)
        total = simular_perdidas(CARTERA_DEMO, **opciones)
        self.assertGreater(np.count_nonzero(total.perdidas == 0), 1000)
        filas = aportes_segmentos(CARTERA_DEMO, SEGMENTOS_DEMO, confianza=0.5, **opciones)
        for f in filas:
            self.assertAlmostEqual(f.aporte_es, f.media_simulada * 2)

    def test_empates_positivos_con_distinta_composicion(self):
        # Peor mitad: una trayectoria de 8 y media de cada trayectoria de 4.
        valores = ([0, 4, 4, 8], [0, 4, 0, 4], [0, 0, 4, 4])
        corridas = [Simulacion(np.array(v, dtype=float), sum(v) / 4) for v in valores]
        with patch("portfolio_risk.informe_cartera.simular_perdidas", side_effect=corridas):
            filas = aportes_segmentos(CARTERA_DEMO, SEGMENTOS_DEMO, confianza=0.5, simulaciones=4)
        self.assertEqual([f.aporte_es for f in filas], [3.0, 3.0])

    def test_rechaza_clasificacion_incompleta(self):
        with self.assertRaisesRegex(ValueError, "segmento"):
            aportes_segmentos(CARTERA_DEMO, {"A": "Uno"})
