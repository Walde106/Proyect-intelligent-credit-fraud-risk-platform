"""Escenarios sintéticos de amortización de principal en unidades monetarias."""
import csv
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

from credit_risk.ead_model import ead_principal


def simular():
    origen = date(2021, 1, 1)
    principal = D("10000.00")
    cuota = D("2500.00")
    febrero, marzo, abril, mayo = [date(2021, mes, 1) for mes in range(2, 6)]
    regularizacion = date(2021, 3, 10)
    contrato = [(dia, cuota) for dia in (febrero, marzo, abril, mayo)]
    escenarios = {
        "puntual": contrato,
        "atraso": [(febrero, cuota), (regularizacion, cuota), (abril, cuota), (mayo, cuota)],
        "parcial": [(febrero, cuota), (marzo, D("1000.00")), (regularizacion, D("1500.00")),
                    (abril, cuota), (mayo, cuota)],
    }
    un_dia = timedelta(days=1)
    fechas = sorted({origen, marzo-un_dia} | {
        dia + desplazamiento for dia in [febrero, marzo, regularizacion, abril, mayo]
        for desplazamiento in [timedelta(0), un_dia]
    })
    filas = []
    for dia in fechas:
        contractual = ead_principal(principal, origen, dia, contrato)
        for escenario, pagos in escenarios.items():
            efectiva = ead_principal(principal, origen, dia, pagos)
            filas.append(dict(fecha=dia, escenario=escenario, principal_contractual=contractual,
                              ead_segun_pagos=efectiva, exceso_sobre_contrato=efectiva-contractual))
    return filas


if __name__ == "__main__":
    filas = simular()
    carpeta = Path(__file__).resolve().parents[1] / "outputs/metrics/lgd_ead_v1"
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = carpeta / "ead_cronograma_sintetico.csv"
    with archivo.open("w", newline="", encoding="utf-8") as salida:
        writer = csv.DictWriter(salida, fieldnames=list(filas[0]))
        writer.writeheader()
        writer.writerows(filas)
    for fila in filas:
        if fila["fecha"] == date(2021, 3, 2):
            print(f'{fila["escenario"]}: EAD={fila["ead_segun_pagos"]:.2f} | '
                  f'exceso sobre contrato={fila["exceso_sobre_contrato"]:.2f}')
    print("Cronograma sintético:", archivo)
