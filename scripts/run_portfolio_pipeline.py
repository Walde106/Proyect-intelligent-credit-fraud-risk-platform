"""Control de la media de pérdidas simuladas contra su valor teórico.

Cartera sintética de tres deudores vigentes, horizonte de doce meses desde
el corte del 31/12/2025 y pérdidas nominales en USD. PD, LGD y EAD se
mantienen fijas. La dependencia latente del 20 % es un supuesto de
sensibilidad. El control de cuatro errores estándar es una tolerancia
numérica del ejemplo con semilla fija.
"""

from portfolio_risk.monte_carlo import Exposicion, simular_perdidas


def main() -> int:
    cartera = (
        Exposicion("A", pd_12m=0.02, ead=10_000, lgd=0.40, rho=0.20),
        Exposicion("B", pd_12m=0.05, ead=8_000, lgd=0.50, rho=0.20),
        Exposicion("C", pd_12m=0.10, ead=5_000, lgd=0.60, rho=0.20),
    )
    print("Cartera sintética | USD | 12 meses | N=100000 | semilla=42 | lote=4096")
    print("Modelo         EL teórica      Media      Error   Desv. pérdida   EE media")
    correcto = True
    for etiqueta, factor in (("Independiente", False), ("Factor común", True)):
        r = simular_perdidas(cartera, factor_comun=factor)
        error = r.media - r.el_analitica
        print(
            f"{etiqueta:<14} {r.el_analitica:10.2f} {r.media:10.2f} {error:10.2f}"
            f" {r.desviacion:15.2f} {r.error_estandar:10.2f}"
        )
        correcto = correcto and abs(error) <= 4 * r.error_estandar
    print(f"Ambas medias dentro de 4 errores estándar: {correcto}")
    return 0 if correcto else 1


if __name__ == "__main__":
    raise SystemExit(main())
