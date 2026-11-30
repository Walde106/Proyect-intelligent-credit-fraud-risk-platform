from dataclasses import replace
from datetime import date

import pytest

from ifrs9.staging import Expediente, asignar_etapa


CORTE = date(2025, 12, 31)
BASE = Expediente(
    prestamo_id="SYN-A",
    fecha_corte=CORTE,
    fecha_disponibilidad=CORTE,
    referencia_evidencia="SYN-A/evaluacion-v1",
    dias_mora=0,
    aumento_riesgo_vida=False,
    senal_cualitativa=False,
    deterioro_crediticio=False,
)


@pytest.mark.parametrize(
    ("cambios", "etapa", "motivo"),
    [
        ({}, 1, "sin_indicios_sicr"),
        ({"dias_mora": 30}, 1, "sin_indicios_sicr"),
        ({"dias_mora": 31}, 2, "presuncion_mora_superior_30"),
        ({"dias_mora": 89}, 2, "presuncion_mora_superior_30"),
        ({"dias_mora": 90}, None, "revisar_default_y_deterioro_mora_90"),
        ({"senal_cualitativa": True}, 2, "senal_cualitativa_sicr"),
        ({"aumento_riesgo_vida": True}, 2, "aumento_significativo_riesgo_vida"),
        (
            {"dias_mora": 90, "deterioro_crediticio": True},
            3,
            "deterioro_crediticio_documentado",
        ),
        ({"deterioro_crediticio": True}, 3, "deterioro_crediticio_documentado"),
        (
            {"dias_mora": 31, "referencia_refutacion_30": "SYN/ref-01"},
            1,
            "mora_refutada_sin_otros_indicios",
        ),
        (
            {
                "dias_mora": 31,
                "referencia_refutacion_30": "SYN/ref-01",
                "senal_cualitativa": True,
            },
            2,
            "senal_cualitativa_sicr",
        ),
        ({"aumento_riesgo_vida": None}, None, "falta_comparacion_riesgo_vida"),
        ({"dias_mora": None}, None, "faltan_dias_mora"),
        ({"deterioro_crediticio": None}, None, "falta_evaluacion_deterioro"),
        ({"etapa_anterior": 2}, None, "falta_evidencia_cura"),
        (
            {"etapa_anterior": 2, "referencia_cura": "SYN/cura-01"},
            1,
            "cura_documentada",
        ),
        (
            {"fecha_disponibilidad": date(2026, 1, 1), "deterioro_crediticio": True},
            None,
            "evidencia_posterior_al_corte",
        ),
        ({"referencia_evidencia": ""}, None, "falta_referencia_evidencia"),
    ],
)
def test_asignacion_al_corte(cambios, etapa, motivo):
    expediente = replace(BASE, **cambios)
    decision = asignar_etapa(expediente)

    assert decision.etapa == etapa
    assert motivo in decision.motivos
    assert decision.expediente == expediente
    assert decision.version_politica == "0.1"


@pytest.mark.parametrize(
    "cambios",
    [
        {"dias_mora": -1},
        {"dias_mora": 30.5},
        {"dias_mora": 30, "referencia_refutacion_30": "SYN/ref-01"},
        {"senal_cualitativa": "False"},
    ],
)
def test_rechaza_entradas_invalidas(cambios):
    with pytest.raises(ValueError):
        asignar_etapa(replace(BASE, **cambios))