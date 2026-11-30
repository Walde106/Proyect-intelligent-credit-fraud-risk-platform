"""Escenarios sintéticos de amortización de principal en unidades monetarias."""
import csv
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

from credit_risk.ead_model import ead_principal
from credit_risk.lgd_model import calcular_lgd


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


def severidad_por_escenario(cronograma):
    """Desde el default, los dos recuperos sustituyen los pagos futuros del cronograma."""
    fecha_default = date(2021, 3, 2)
    cierre = date(2023, 3, 2)
    tasa = D("0.10")
    flujos = [(date(2022, 3, 2), D("1210"), D("110")), (cierre, D("1331"), D("121"))]
    resultados = []
    for fila in cronograma:
        if fila["fecha"] != fecha_default:
            continue
        ead = fila["ead_segun_pagos"]
        perdida = calcular_lgd(ead, fecha_default, cierre, tasa, flujos, cerrado=True)
        resultados.append(dict(escenario=fila["escenario"], fecha_default=fecha_default,
                               fecha_cierre=cierre, ead=ead, vp_recuperos=perdida.vp_neto_al_default,
                               perdida=perdida.perdida_a_corte, lgd=perdida.lgd_final))
    if sorted(r["escenario"] for r in resultados) != ["atraso", "parcial", "puntual"]:
        raise ValueError("Se esperaba una exposición por escenario al inicio del 2 de marzo.")
    return resultados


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
    resultados = severidad_por_escenario(filas)
    archivo_lgd = carpeta / "ead_lgd_escenarios_sinteticos.csv"
    with archivo_lgd.open("w", newline="", encoding="utf-8") as salida:
        writer = csv.DictWriter(salida, fieldnames=list(resultados[0]))
        writer.writeheader()
        writer.writerows(resultados)
    for r in resultados:
        print(f'{r["escenario"]}: EAD={r["ead"]:.2f} | VP={r["vp_recuperos"]:.2f} | '
              f'Perdida={r["perdida"]:.2f} | LGD={r["lgd"]:.2%}')
    print("Severidad sintética:", archivo_lgd)
