"""Control de la media de pérdidas simuladas contra su valor teórico.

Cartera sintética de tres deudores vigentes, horizonte de doce meses desde
el corte del 31/12/2025 y pérdidas nominales en USD. PD, LGD y EAD se
mantienen fijas. La dependencia latente del 20 % es un supuesto de
sensibilidad. El control de cuatro errores estándar es una tolerancia
numérica del ejemplo con semilla fija.
"""

from argparse import ArgumentParser

from portfolio_risk.informe_cartera import CARTERA_DEMO, SEGMENTOS_DEMO, aportes_segmentos
from portfolio_risk.monte_carlo import simular_perdidas
from portfolio_risk.stress_testing import evaluar_estres
from portfolio_risk.var_es import medir_cola


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--estabilidad", action="store_true", help="Comparar semillas y tamaños")
    parser.add_argument(
        "--estres", action="store_true", help="Comparar cuatro shocks y su efecto conjunto"
    )
    parser.add_argument("--segmentos", action="store_true", help="Atribuir la cola por PD al corte")
    opciones = parser.parse_args()
    cartera = CARTERA_DEMO
    print("Cartera sintética | USD | 12 meses | N=100000 | semilla=42 | lote=4096")
    print("Modelo         EL teórica      Media      Error   Desv. pérdida   EE media")
    filas_cola = []
    correcto = True
    for etiqueta, factor in (("Independiente", False), ("Factor común", True)):
        r = simular_perdidas(cartera, factor_comun=factor)
        error = r.media - r.el_analitica
        print(
            f"{etiqueta:<14} {r.el_analitica:10.2f} {r.media:10.2f} {error:10.2f}"
            f" {r.desviacion:15.2f} {r.error_estandar:10.2f}"
        )
        for nivel in (0.95, 0.99):
            cola = medir_cola(r.perdidas, confianza=nivel, el_analitica=r.el_analitica)
            filas_cola.append((etiqueta, nivel, cola))
        correcto = correcto and abs(error) <= 4 * r.error_estandar
    print(f"Ambas medias dentro de 4 errores estándar: {correcto}")
    print("Modelo         Nivel       VaR          ES     Capital (USD)")
    for etiqueta, nivel, cola in filas_cola:
        print(
            f"{etiqueta:<14} {nivel:5.0%} {cola.var:9.2f} {cola.es:11.2f}"
            f" {cola.capital_economico:13.2f}"
        )
    if opciones.estabilidad:
        print("Estabilidad al 99 % | rangos entre semillas 7, 42 y 2026 | USD")
        print("Modelo              N     VaR mín     VaR máx      ES mín      ES máx")
        for etiqueta, factor in (("Independiente", False), ("Factor común", True)):
            for n in (10_000, 100_000):
                colas = []
                for semilla in (7, 42, 2026):
                    r = simular_perdidas(
                        cartera, factor_comun=factor, simulaciones=n, semilla=semilla
                    )
                    colas.append(
                        medir_cola(r.perdidas, confianza=0.99, el_analitica=r.el_analitica)
                    )
                valores_var = [c.var for c in colas]
                valores_es = [c.es for c in colas]
                print(
                    f"{etiqueta:<14} {n:6} {min(valores_var):11.2f} {max(valores_var):11.2f}"
                    f" {min(valores_es):11.2f} {max(valores_es):11.2f}"
                )
    if opciones.estres:
        print("Estrés a 12 meses | factor común | confianza 99 % | USD")
        print("Escenario            EAD      HHI         EL       VaR         ES     Capital")
        for fila in evaluar_estres(cartera):
            print(
                f"{fila.escenario:<15} {fila.ead_total:8.0f} {fila.hhi_ead:8.4f}"
                f" {fila.el_analitica:10.2f} {fila.cola.var:9.2f}"
                f" {fila.cola.es:10.2f} {fila.cola.capital_economico:11.2f}"
            )
    if opciones.segmentos:
        print("Aportes a la cola de cartera | factor común | confianza 99 % | USD")
        print("Segmento                   EAD        EL       Media    Aporte al ES")
        for fila in aportes_segmentos(cartera, SEGMENTOS_DEMO):
            print(
                f"{fila.segmento:<21} {fila.ead:8.0f} {fila.el_analitica:9.2f}"
                f" {fila.media_simulada:11.2f} {fila.aporte_es:14.2f}"
            )
    return 0 if correcto else 1


if __name__ == "__main__":
    raise SystemExit(main())
