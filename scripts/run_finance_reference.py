"""Reconstruye el contrato sintético anual de la Fase 8 y emite sus resultados."""

import json
from decimal import Decimal
from pathlib import Path

from finance.pricing import minimum_annual_rate
from finance.profitability import annual_profitability
from finance.raroc import annual_raroc


def main():
    d = Decimal
    costos = dict(funding_cost=d("55"), operating_cost=d("25"), expected_loss=d("20"),
                  tax_rate=d("0"))
    meta = dict(economic_capital=d("200"), hurdle_rate=d("0.20"), tax_basis="before_tax")
    principal, oferta = d("1000"), d("0.15")
    margen = annual_profitability(gross_income=principal * oferta, **costos)
    retorno = annual_raroc(margen, **meta)
    precio = minimum_annual_rate(principal=principal, fee_income=d("0"), **costos, **meta)
    if (margen.profit_before_tax, retorno.raroc, precio.annual_interest_rate) != (
            d("50"), d("0.25"), d("0.14")):
        raise ValueError("No concilia el caso manual de Fase 8.")
    resultado = dict(origen="sintético Fase 8", moneda="USD", meses=12, principal=principal,
                     oferta=oferta, comision=d("0"), costos=costos, capital=meta["economic_capital"],
                     objetivo=meta["hurdle_rate"], base_fiscal=meta["tax_basis"],
                     beneficio=margen.profit_before_tax, raroc=retorno.raroc, tasa_minima=precio.annual_interest_rate)
    destino = Path(__file__).resolve().parents[1] / "outputs/metrics/finance_v1/caso_anual.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(resultado, default=str, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Beneficio USD {margen.profit_before_tax:.2f} | RAROC {retorno.raroc:.2%} "
          f"| Tasa mínima {precio.annual_interest_rate:.2%}")


if __name__ == "__main__":
    main()
