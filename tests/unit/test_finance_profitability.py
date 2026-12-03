"""Comprobaciones manuales del paso 8.1."""

import unittest
from decimal import Decimal

from finance.profitability import annual_profitability


class TestAnnualProfitability(unittest.TestCase):
    def setUp(self):
        self.case = {
            "gross_income": Decimal("150"),
            "funding_cost": Decimal("55"),
            "operating_cost": Decimal("25"),
            "expected_loss": Decimal("20"),
            "tax_rate": Decimal("0"),
        }

    def test_guide_example(self):
        result = annual_profitability(**self.case)
        self.assertEqual(result.margin_before_risk, Decimal("70"))
        self.assertEqual(result.expected_loss, Decimal("20"))
        self.assertEqual(result.profit_before_tax, Decimal("50"))
        self.assertEqual(result.profit_after_tax, Decimal("50"))

    def test_tax_on_adjusted_profit(self):
        self.case["tax_rate"] = Decimal("0.30")
        result = annual_profitability(**self.case)
        self.assertEqual(result.tax, Decimal("15"))
        self.assertEqual(result.profit_after_tax, Decimal("35"))

    def test_loss_has_no_tax_credit(self):
        self.case.update(expected_loss=Decimal("80"), tax_rate=Decimal("0.30"))
        result = annual_profitability(**self.case)
        self.assertEqual(result.tax, Decimal("0"))
        self.assertEqual(result.profit_after_tax, Decimal("-10"))

    def test_zero_expected_loss(self):
        self.case["expected_loss"] = Decimal("0")
        result = annual_profitability(**self.case)
        self.assertEqual(result.profit_before_tax, result.margin_before_risk)

    def test_invalid_inputs(self):
        for field, value in (
            ("expected_loss", Decimal("-1")),
            ("tax_rate", Decimal("30")),
            ("funding_cost", Decimal("NaN")),
            ("operating_cost", Decimal("Infinity")),
        ):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                annual_profitability(**{**self.case, field: value})


if __name__ == "__main__":
    unittest.main()
