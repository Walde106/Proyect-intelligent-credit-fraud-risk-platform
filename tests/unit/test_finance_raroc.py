"""Pruebas del RAROC a partir del margen calculado en el paso 8.1."""

import unittest
from decimal import Decimal

from finance.profitability import annual_profitability
from finance.raroc import annual_raroc


class TestAnnualRaroc(unittest.TestCase):
    def setUp(self):
        self.inputs = {
            "gross_income": Decimal("150"),
            "funding_cost": Decimal("55"),
            "operating_cost": Decimal("25"),
            "expected_loss": Decimal("20"),
            "tax_rate": Decimal("0.30"),
        }
        self.profitability = annual_profitability(**self.inputs)
        self.options = {
            "economic_capital": Decimal("200"),
            "tax_basis": "before_tax",
            "hurdle_rate": Decimal("0.20"),
        }

    def test_guide_case_before_tax(self):
        result = annual_raroc(self.profitability, **self.options)
        self.assertEqual(result.adjusted_profit, Decimal("50"))
        self.assertEqual(result.raroc, Decimal("0.25"))
        self.assertTrue(result.meets_hurdle)

    def test_after_tax_hurdle(self):
        self.options["tax_basis"] = "after_tax"
        result = annual_raroc(self.profitability, **self.options)
        self.assertEqual(result.adjusted_profit, Decimal("35"))
        self.assertEqual(result.raroc, Decimal("0.175"))
        self.assertFalse(result.meets_hurdle)

    def test_share_allocates_capital_only(self):
        self.options.update(economic_capital=Decimal("1000"), capital_share=Decimal("0.20"))
        result = annual_raroc(self.profitability, **self.options)
        self.assertEqual(result.allocated_capital, Decimal("200"))
        self.assertEqual(result.raroc, Decimal("0.25"))

    def test_equal_to_target(self):
        self.options["hurdle_rate"] = Decimal("0.25")
        self.assertTrue(annual_raroc(self.profitability, **self.options).meets_hurdle)

    def test_negative_profit(self):
        self.inputs["expected_loss"] = Decimal("80")
        result = annual_raroc(annual_profitability(**self.inputs), **self.options)
        self.assertEqual(result.raroc, Decimal("-0.05"))
        self.assertFalse(result.meets_hurdle)

    def test_invalid_capital_or_allocation(self):
        for name, value in (
            ("economic_capital", Decimal("0")),
            ("economic_capital", Decimal("-1")),
            ("capital_share", Decimal("0")),
            ("capital_share", Decimal("1.01")),
            ("hurdle_rate", Decimal("NaN")),
        ):
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                annual_raroc(self.profitability, **{**self.options, name: value})

    def test_unknown_tax_basis(self):
        self.options["tax_basis"] = "monthly"
        with self.assertRaises(ValueError):
            annual_raroc(self.profitability, **self.options)
