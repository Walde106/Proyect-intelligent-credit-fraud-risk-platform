"""Ejecutar desde la raíz con el paquete del proyecto instalado en el entorno."""

from decimal import Decimal

from ifrs9.cierre_sintetico import ejecutar_cierre


def main() -> int:
    resultado = ejecutar_cierre()
    print("Cierre sintético al 31/12/2025 | Consumo | USD")
    for prestamo, valor in resultado.cierre.items():
        print(
            f"{prestamo} | etapa {valor.posicion.grupo.etapa} | "
            f"ECL {valor.saldo:.2f} | {', '.join(valor.decision.motivos)}"
        )
    for grupo, fila in resultado.conciliacion.filas.items():
        print(
            f"Etapa {grupo.etapa} | apertura {fila.apertura:.2f} | "
            f"cierre calculado {fila.cierre_calculado:.2f} | mayor {fila.mayor_cierre}"
        )
    total = sum((v.saldo for v in resultado.cierre.values()), Decimal("0.00"))
    print(f"Previsión total USD {total:.2f} | cuadra={resultado.conciliacion.cuadra}")
    return 0 if resultado.conciliacion.cuadra else 1


if __name__ == "__main__":
    raise SystemExit(main())
