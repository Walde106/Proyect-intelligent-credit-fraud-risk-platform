"""Cierre de tres préstamos sintéticos en USD con saldos de mayor independientes."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .ecl import PerfilPerdida, calcular_ecl_etapa_3, calcular_ecl_etapas_1_2
from .macro_scenarios import EscenarioMacro, construir_proyecciones
from .reconciliation import (
    Conciliacion,
    Grupo,
    Movimiento,
    Posicion,
    conciliar,
    importe_contable,
)
from .staging import DecisionEtapa, Expediente, asignar_etapa

APERTURA = date(2025, 11, 30)
CIERRE = date(2025, 12, 31)
PRESTAMOS = ("A", "B", "C")
NOMBRES = ("favorable", "base", "adverso")
PESOS_INICIALES = (0.0, 1.0, 0.0)
PESOS_FINALES = (0.2, 0.6, 0.2)
D = Decimal


@dataclass(frozen=True)
class Valoracion:
    decision: DecisionEtapa
    posicion: Posicion
    por_escenario: dict[str, float]
    ecl_ponderada: float
    saldo: Decimal


@dataclass(frozen=True)
class CierreSintetico:
    apertura: dict[str, Valoracion]
    cierre_pesos_iniciales: dict[str, Valoracion]
    cierre: dict[str, Valoracion]
    movimientos: tuple[Movimiento, ...]
    conciliacion: Conciliacion


def _valorar(prestamo: str, corte: date, pesos: tuple[float, ...]) -> Valoracion:
    es_cierre = corte == CIERRE
    etapa_previa = {"A": 1, "B": 1, "C": 3}[prestamo] if es_cierre else None
    expediente = Expediente(
        prestamo_id=prestamo,
        fecha_corte=corte,
        fecha_disponibilidad=corte,
        referencia_evidencia=f"SYN/{corte}/{prestamo}/v1",
        dias_mora=31 if prestamo == "B" and es_cierre else 0,
        aumento_riesgo_vida=False,
        senal_cualitativa=False,
        deterioro_crediticio=prestamo == "C",
        etapa_anterior=etapa_previa,
    )
    decision = asignar_etapa(expediente)
    etapa = decision.etapa
    if etapa is None:
        raise ValueError(f"{prestamo}: expediente pendiente de revisión")

    # Misma grilla de fechas calendario para los dos cierres. En diciembre
    # de 2025 no se prevén primeros defaults ni cobros en este ejemplo.
    tasas = (0.02, 0.03)
    ead = (1000.0, 900.0)
    if prestamo == "B":
        tasas = (0.02,) + (0.0,) * 11 + (0.10,)
        ead = (1000.0,) * 13
    if not es_cierre:
        tasas = (0.0, *tasas)
        ead = (1000.0, *ead)

    escenarios = [
        EscenarioMacro(nombre, peso, corte, f"SYN/{corte}/{nombre}/v1", (brecha,) * len(tasas))
        for nombre, peso, brecha in zip(NOMBRES, pesos, (-1.0, 0.0, 2.0), strict=True)
    ]
    proyecciones = construir_proyecciones(escenarios, tasas, corte)
    if etapa == 3:
        # Enero de 2026: cobro neto único; USD 1.000 de importe bruto.
        cobros = {
            nombre: (monto,) if es_cierre else (0.0, monto)
            for nombre, monto in zip(NOMBRES, (650.0, 600.0, 450.0), strict=True)
        }
        ecl = calcular_ecl_etapa_3(1000.0, 0.0, proyecciones, cobros)
    else:
        perfil = PerfilPerdida(ead, (0.4,) * len(ead))
        ecl = calcular_ecl_etapas_1_2(
            etapa, len(tasas), 0.0, proyecciones, dict.fromkeys(NOMBRES, perfil)
        )

    return Valoracion(
        decision, Posicion(prestamo, Grupo("Consumo", "USD", etapa)),
        ecl.por_escenario, ecl.total_ponderado, importe_contable(ecl.total_ponderado),
    )


def ejecutar_cierre() -> CierreSintetico:
    """Atribuye primero el cambio de etapa y después el cambio de pesos."""
    apertura = {p: _valorar(p, APERTURA, PESOS_INICIALES) for p in PRESTAMOS}
    sin_cambio_pesos = {p: _valorar(p, CIERRE, PESOS_INICIALES) for p in PRESTAMOS}
    cierre = {p: _valorar(p, CIERRE, PESOS_FINALES) for p in PRESTAMOS}

    movimientos = []
    for prestamo in PRESTAMOS:
        inicial = apertura[prestamo]
        intermedia = sin_cambio_pesos[prestamo]
        final = cierre[prestamo]
        if inicial.posicion != final.posicion:
            movimientos.append(Movimiento(
                f"{prestamo}-traspaso", CIERRE, inicial.posicion, "traspaso_etapa",
                inicial.saldo, final.posicion.grupo.etapa,
            ))
        # Con TIE cero, sin flujos en diciembre y el mes que entra al
        # horizonte de 12 meses sin defaults, el puro paso del tiempo vale cero.
        delta = intermedia.saldo - inicial.saldo
        if delta:
            if inicial.posicion == final.posicion:
                raise ValueError(f"{prestamo}: cambio previo al escenario sin causa atribuida")
            movimientos.append(Movimiento(
                f"{prestamo}-etapa", CIERRE, final.posicion, "efecto_etapa", delta,
            ))
        delta_pesos = final.saldo - intermedia.saldo
        if delta_pesos:
            movimientos.append(Movimiento(
                f"{prestamo}-pesos", CIERRE, final.posicion, "escenario", delta_pesos,
            ))

    # Saldos de control declarados separadamente del auxiliar y sus movimientos.
    g1, g2, g3 = (Grupo("Consumo", "USD", n) for n in (1, 2, 3))
    control = conciliar(
        APERTURA, CIERRE,
        {v.posicion: v.saldo for v in apertura.values()},
        {v.posicion: v.saldo for v in cierre.values()},
        movimientos,
        {g1: D("26.58"), g2: D("0.00"), g3: D("400.00")},
        {g1: D("19.49"), g2: D("49.47"), g3: D("420.00")},
    )
    return CierreSintetico(apertura, sin_cambio_pesos, cierre, tuple(movimientos), control)
