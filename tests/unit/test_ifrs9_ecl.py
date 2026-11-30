from datetime import date

import pytest

from ifrs9.ecl import PerfilPerdida, calcular_ecl_etapa_3, calcular_ecl_etapas_1_2
from ifrs9.macro_scenarios import EscenarioMacro, construir_proyecciones

CORTE = date(2025, 12, 31)


def proyectar(pd_base, pesos=(0.0, 1.0, 0.0)):
    nombres = ("favorable", "base", "adverso")
    brechas = (-1.0, 0.0, 2.0)
    escenarios = [
        EscenarioMacro(nombre, peso, CORTE, f"SYN/{nombre}", (brecha,) * len(pd_base))
        for nombre, peso, brecha in zip(nombres, pesos, brechas, strict=True)
    ]
    return construir_proyecciones(escenarios, pd_base, CORTE)


def perfiles_comunes(proyecciones, ead, lgd):
    return {nombre: PerfilPerdida(ead, lgd) for nombre in proyecciones}


@pytest.mark.parametrize(
    ("tasa", "pesos", "esperado"),
    [
        (0.0, (0.0, 1.0, 0.0), 18.584),
        (0.12, (0.0, 1.0, 0.0), 18.3107675303),
        (0.0, (0.2, 0.6, 0.2), 19.4889),
    ],
)
def test_reproduce_importes_de_referencia(tasa, pesos, esperado):
    proyecciones = proyectar((0.02, 0.03), pesos)
    perfiles = perfiles_comunes(proyecciones, (1000.0, 900.0), (0.4, 0.4))
    resultado = calcular_ecl_etapas_1_2(1, 2, tasa, proyecciones, perfiles)
    assert resultado.total_ponderado == pytest.approx(esperado)


def test_default_en_mes_13_distingue_etapa_1_de_etapa_2():
    proyecciones = proyectar((0.0,) * 12 + (0.10,))
    perfiles = perfiles_comunes(proyecciones, (1000.0,) * 13, (0.4,) * 13)

    etapa_1 = calcular_ecl_etapas_1_2(1, 13, 0.0, proyecciones, perfiles)
    etapa_2 = calcular_ecl_etapas_1_2(2, 13, 0.0, proyecciones, perfiles)

    assert etapa_1.total_ponderado == 0.0
    assert etapa_2.total_ponderado == pytest.approx(40.0)


def test_rechaza_cobertura_insuficiente_en_etapa_2():
    proyecciones = proyectar((0.02, 0.03))
    perfiles = perfiles_comunes(proyecciones, (1000.0, 900.0), (0.4, 0.4))
    with pytest.raises(ValueError, match="cobertura insuficiente"):
        calcular_ecl_etapas_1_2(2, 24, 0.0, proyecciones, perfiles)


def test_exposicion_cero_genera_perdida_cero():
    proyecciones = proyectar((0.02,))
    perfiles = perfiles_comunes(proyecciones, (0.0,), (0.4,))
    resultado = calcular_ecl_etapas_1_2(1, 1, 0.12, proyecciones, perfiles)
    assert resultado.total_ponderado == 0.0


def test_aplica_la_lgd_del_mismo_escenario_que_la_pd():
    proyecciones = proyectar((0.02,), (0.2, 0.6, 0.2))
    perfiles = {
        "favorable": PerfilPerdida((1000.0,), (0.2,)),
        "base": PerfilPerdida((1000.0,), (0.4,)),
        "adverso": PerfilPerdida((1000.0,), (0.8,)),
    }
    resultado = calcular_ecl_etapas_1_2(1, 1, 0.0, proyecciones, perfiles)

    assert resultado.por_escenario == pytest.approx(
        {"favorable": 3.0, "base": 8.0, "adverso": 24.0}
    )
    assert resultado.total_ponderado == pytest.approx(10.2)


def test_etapa_3_reconoce_perdida_por_cobro_tardio():
    proyecciones = proyectar((0.02,))
    tasa = 0.12
    # Al corte, el importe bruto equivale a 100 contractuales en el mes 1.
    bruto = 100.0 / (1.0 + tasa) ** (1.0 / 12.0)
    puntual = {nombre: (100.0,) for nombre in proyecciones}
    tardio = {nombre: (0.0, 100.0) for nombre in proyecciones}

    a_tiempo = calcular_ecl_etapa_3(bruto, tasa, proyecciones, puntual)
    con_atraso = calcular_ecl_etapa_3(bruto, tasa, proyecciones, tardio)

    assert a_tiempo.total_ponderado == pytest.approx(0.0, abs=1e-10)
    assert con_atraso.total_ponderado == pytest.approx(0.9311249538)


def test_etapa_3_sin_recuperacion_pierde_el_importe_bruto():
    proyecciones = proyectar((0.02,))
    cobros = {nombre: (0.0,) for nombre in proyecciones}
    resultado = calcular_ecl_etapa_3(5000.0, 0.12, proyecciones, cobros)
    assert resultado.total_ponderado == pytest.approx(5000.0)