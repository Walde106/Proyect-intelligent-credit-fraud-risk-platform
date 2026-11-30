import pytest

from ifrs9.pd_term_structure import construir_curva_pd


def test_reproduce_ejemplo_de_dos_meses():
    primero, segundo = construir_curva_pd([0.02, 0.03])

    assert [primero.mes, segundo.mes] == [1, 2]
    assert primero.supervivencia_inicio == 1.0
    assert primero.pd_marginal == pytest.approx(0.02)
    assert primero.supervivencia_fin == pytest.approx(0.98)
    assert segundo.supervivencia_inicio == primero.supervivencia_fin
    assert segundo.pd_condicional == pytest.approx(0.03)
    assert segundo.pd_marginal == pytest.approx(0.0294)
    assert segundo.pd_acumulada == pytest.approx(0.0494)
    assert segundo.supervivencia_fin == pytest.approx(0.9506)


def test_concilia_probabilidades_en_cada_horizonte():
    curva = construir_curva_pd([0.01] * 12)
    suma_marginal = 0.0

    for periodo in curva:
        suma_marginal += periodo.pd_marginal
        supervivencia_esperada = 0.99 ** periodo.mes

        assert periodo.supervivencia_fin == pytest.approx(supervivencia_esperada)
        assert periodo.pd_acumulada == pytest.approx(1.0 - supervivencia_esperada)
        assert suma_marginal == pytest.approx(periodo.pd_acumulada)


def test_agotamiento_de_la_cartera():
    primero, segundo, tercero = construir_curva_pd([0.0, 1.0, 0.40])

    assert primero.pd_marginal == 0.0
    assert segundo.pd_marginal == 1.0
    assert segundo.supervivencia_fin == 0.0
    assert tercero.pd_marginal == 0.0
    assert tercero.pd_acumulada == 1.0


@pytest.mark.parametrize(
    ("valor", "error_esperado"),
    [
        (-0.01, ValueError),
        (1.01, ValueError),
        (float("nan"), ValueError),
        (float("inf"), ValueError),
        (True, TypeError),
        ("0.03", TypeError),
        (None, TypeError),
    ],
)
def test_rechaza_pd_invalida_e_identifica_el_mes(valor, error_esperado):
    with pytest.raises(error_esperado, match="Mes 2"):
        construir_curva_pd([0.02, valor])


def test_rechaza_curva_vacia():
    with pytest.raises(ValueError, match="al menos un mes"):
        construir_curva_pd([])
