"""Controles manuales del precio mínimo y de su conciliación con RAROC."""

import unittest
from decimal import Decimal

from finance.pricing import minimum_annual_rate


class TestAnnualPricing(unittest.TestCase):
    def setUp(self):
        self.inputs = {
            "principal": Decimal("1000"),
            "fee_income": Decimal("0"),
            "funding_cost": Decimal("55"),
            "operating_cost": Decimal("25"),
            "expected_loss": Decimal("20"),
            "tax_rate": Decimal("0.30"),
            "economic_capital": Decimal("200"),
            "tax_basis": "before_tax",
            "hurdle_rate": Decimal("0.20"),
        }

    def test_guide_costs_and_target(self):
        quote = minimum_annual_rate(**self.inputs)
        self.assertEqual(quote.annual_interest_rate, Decimal("0.14"))
        self.assertEqual(quote.assessment.adjusted_profit, Decimal("40"))
        self.assertEqual(quote.assessment.raroc, Decimal("0.20"))
        self.assertTrue(quote.assessment.meets_hurdle)

    def test_fixed_fee_reduces_required_interest(self):
        self.inputs["fee_income"] = Decimal("10")
        self.assertEqual(minimum_annual_rate(**self.inputs).annual_interest_rate, Decimal("0.13"))

    def test_after_tax_price_is_first_qualifying_basis_point(self):
        self.inputs["tax_basis"] = "after_tax"
        quote = minimum_annual_rate(**self.inputs)
        self.assertEqual(quote.annual_interest_rate, Decimal("0.1572"))
        self.assertEqual(quote.assessment.adjusted_profit, Decimal("40.04"))
        self.assertTrue(quote.assessment.meets_hurdle)
        previous_profit = (Decimal("157.10") - Decimal("100")) * Decimal("0.70")
        self.assertLess(previous_profit, Decimal("40"))

    def test_fee_alone_covers_target(self):
        self.inputs["fee_income"] = Decimal("150")
        quote = minimum_annual_rate(**self.inputs)
        self.assertEqual(quote.annual_interest_rate, Decimal("0"))
        self.assertTrue(quote.assessment.meets_hurdle)

    def test_allocated_capital(self):
        self.inputs.update(economic_capital=Decimal("1000"), capital_share=Decimal("0.20"))
        quote = minimum_annual_rate(**self.inputs)
        self.assertEqual(quote.assessment.allocated_capital, Decimal("200"))
        self.assertEqual(quote.annual_interest_rate, Decimal("0.14"))

    def test_unreachable_after_tax_target(self):
        self.inputs.update(tax_rate=Decimal("1"), tax_basis="after_tax")
        with self.assertRaisesRegex(ValueError, "inalcanzable"):
            minimum_annual_rate(**self.inputs)

    def test_zero_target_at_full_tax(self):
        self.inputs.update(tax_rate=Decimal("1"), tax_basis="after_tax", hurdle_rate=Decimal("0"))
        self.assertEqual(minimum_annual_rate(**self.inputs).annual_interest_rate, Decimal("0.10"))

    def test_rate_above_initial_search_interval(self):
        self.inputs["principal"] = Decimal("100")
        self.assertEqual(minimum_annual_rate(**self.inputs).annual_interest_rate, Decimal("1.40"))

    def test_invalid_contract(self):
        for name, value in (
            ("principal", Decimal("0")),
            ("principal", Decimal("NaN")),
            ("fee_income", Decimal("-1")),
        ):
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                minimum_annual_rate(**{**self.inputs, name: value})
