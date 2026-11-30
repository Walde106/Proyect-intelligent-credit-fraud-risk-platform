from dataclasses import replace
from datetime import date

import pytest

from ifrs9.macro_scenarios import EscenarioMacro, construir_proyecciones


CORTE = date(2025, 12, 31)
PD_BASE = (0.02, 0.03)

FAVORABLE = EscenarioMacro(
    "favorable", 0.20, CORTE, "SYN-202512-v1/favorable", (-1.0, -1.0)
)
BASE = EscenarioMacro(
    "base", 0.60, CORTE, "SYN-202512-v1/base", (0.0, 0.0)
)
ADVERSO = EscenarioMacro(
    "adverso", 0.20, CORTE, "SYN-202512-v1/adverso", (2.0, 2.0)
)
ESCENARIOS = (FAVORABLE, BASE, ADVERSO)


def test_reproduce_curvas_y_conserva_evidencia():
    resultado = construir_proyecciones(ESCENARIOS, PD_BASE, CORTE)

    esperadas = {
        "favorable": (0.015, 0.0225, 0.0371625),
        "base": (0.02, 0.03, 0.0494),
        "adverso": (0.03, 0.045, 0.07365),
    }
    for escenario in ESCENARIOS:
        proyeccion = resultado[escenario.nombre]
        primero, segundo = proyeccion.curva
        observado = (
            primero.pd_condicional,
            segundo.pd_condicional,
            segundo.pd_acumulada,
        )
        assert observado == pytest.approx(esperadas[escenario.nombre])
        assert proyeccion.escenario == escenario
        assert proyeccion.fecha_corte == CORTE


def test_acepta_peso_cero_y_caso_base_con_peso_uno():
    escenarios = (
        replace(FAVORABLE, peso=0.0),
        replace(BASE, peso=1.0),
        replace(ADVERSO, peso=0.0),
    )
    resultado = construir_proyecciones(escenarios, PD_BASE, CORTE)
    ponderada = sum(
        item.escenario.peso * item.curva[-1].pd_acumulada
        for item in resultado.values()
    )
    assert ponderada == pytest.approx(0.0494)


def test_resultado_independiente_del_orden():
    original = construir_proyecciones(ESCENARIOS, PD_BASE, CORTE)
    invertido = construir_proyecciones(ESCENARIOS[::-1], PD_BASE, CORTE)
    assert original == invertido


def test_aplica_la_brecha_del_mes_correspondiente():
    adverso = replace(ADVERSO, brecha_desempleo_pp=(0.0, 2.0))
    resultado = construir_proyecciones((FAVORABLE, BASE, adverso), PD_BASE, CORTE)
    primero, segundo = resultado["adverso"].curva
    assert primero.pd_condicional == pytest.approx(0.02)
    assert segundo.pd_condicional == pytest.approx(0.045)
    assert segundo.pd_marginal == pytest.approx(0.98 * 0.045)


@pytest.mark.parametrize(
    ("cambios", "error", "mensaje"),
    [
        ({"peso": -0.10}, ValueError, "peso fuera"),
        ({"peso": True}, TypeError, "peso debe ser numérico"),
        ({"peso": 0.30}, ValueError, "sumar uno"),
        ({"nombre": "base"}, ValueError, "Se requiere un escenario"),
        ({"fecha_disponibilidad": date(2026, 1, 1)}, ValueError, "posterior al corte"),
        ({"referencia": ""}, ValueError, "referencia"),
        ({"brecha_desempleo_pp": (2.0,)}, ValueError, "horizonte"),
        ({"brecha_desempleo_pp": (2.0, float("nan"))}, ValueError, "no finita"),
        ({"brecha_desempleo_pp": (2.0, 200.0)}, ValueError, "ajuste fuera"),
    ],
)
def test_rechaza_escenario_invalido(cambios, error, mensaje):
    escenarios = (FAVORABLE, BASE, replace(ADVERSO, **cambios))
    with pytest.raises(error, match=mensaje):
        construir_proyecciones(escenarios, PD_BASE, CORTE)


def test_rechaza_brecha_distinta_de_cero_en_el_escenario_base():
    base = replace(BASE, brecha_desempleo_pp=(0.0, 1.0))
    with pytest.raises(ValueError, match="escenario base debe ser cero"):
        construir_proyecciones((FAVORABLE, base, ADVERSO), PD_BASE, CORTE)