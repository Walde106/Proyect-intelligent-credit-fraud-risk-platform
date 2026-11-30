"""Verificación sintética en unidades monetarias y con expediente cerrado."""
from datetime import date
from decimal import Decimal as D

from credit_risk.ead_model import ead_principal
from credit_risk.lgd_model import calcular_lgd


def main():
    default = date(2021, 1, 1)
    cierre = date(2023, 1, 1)
    ead = ead_principal(D(10000), date(2020, 1, 1), default, [(date(2020, 12, 1), D(2000))])
    resultado = calcular_lgd(ead, default, cierre, D("0.10"), [
        (date(2022, 1, 1), D(1210), D(110)), (cierre, D(1331), D(121)),
    ], cerrado=True)
    if (ead, resultado.vp_neto_al_default, resultado.perdida_a_corte, resultado.lgd_final) != (
        8000, 2000, 6000, D("0.75")
    ):
        raise ValueError("El caso sintético difiere de la referencia.")
    print(f"EAD={ead:.2f} | VP recuperos netos={resultado.vp_neto_al_default:.2f} | "
          f"Perdida={resultado.perdida_a_corte:.2f} | LGD={resultado.lgd_final:.2%}")


if __name__ == "__main__":
    main()
