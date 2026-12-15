import sys
import unittest
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transaction_rules import (
    analyze_transactions, validate_transactions, TransactionDataError,
    RULE_AMOUNT, RULE_CITY, RULE_NIGHT
)

def row(txn_id, customer_id="C001", timestamp="2026-12-01 14:00:00",
        amount=100, city="Chennai", home_city="Chennai"):
    return {
        "txn_id": txn_id, "customer_id": customer_id, "timestamp": timestamp,
        "amount": amount, "merchant_category": "Grocery",
        "city": city, "home_city": home_city,
    }

class TransactionRuleTests(unittest.TestCase):
    def test_exactly_five_times_does_not_trigger(self):
        df = pd.DataFrame([row("1", amount=100), row("2", amount=500)])
        out = analyze_transactions(df)
        self.assertFalse(bool(out.loc[out.txn_id == "2", RULE_AMOUNT].iloc[0]))

    def test_above_five_times_triggers(self):
        df = pd.DataFrame([row("1", amount=100), row("2", amount=501)])
        out = analyze_transactions(df)
        self.assertTrue(bool(out.loc[out.txn_id == "2", RULE_AMOUNT].iloc[0]))

    def test_single_transaction_customer(self):
        out = analyze_transactions(pd.DataFrame([row("1", amount=900)]))
        self.assertFalse(bool(out.iloc[0][RULE_AMOUNT]))

    def test_different_city_triggers(self):
        out = analyze_transactions(pd.DataFrame([row("1", city="Mumbai")]))
        self.assertTrue(bool(out.iloc[0][RULE_CITY]))

    def test_city_comparison_case_insensitive(self):
        out = analyze_transactions(pd.DataFrame([row("1", city="chennai", home_city="CHENNAI")]))
        self.assertFalse(bool(out.iloc[0][RULE_CITY]))

    def test_2200_triggers_night_rule(self):
        out = analyze_transactions(pd.DataFrame([row("1", timestamp="2026-12-01 22:00:00")]))
        self.assertTrue(bool(out.iloc[0][RULE_NIGHT]))

    def test_0559_triggers_night_rule(self):
        out = analyze_transactions(pd.DataFrame([row("1", timestamp="2026-12-01 05:59:00")]))
        self.assertTrue(bool(out.iloc[0][RULE_NIGHT]))

    def test_0600_does_not_trigger_night_rule(self):
        out = analyze_transactions(pd.DataFrame([row("1", timestamp="2026-12-01 06:00:00")]))
        self.assertFalse(bool(out.iloc[0][RULE_NIGHT]))

    def test_three_rules_means_high(self):
        df = pd.DataFrame([
            row("1", amount=100, timestamp="2026-12-01 12:00:00"),
            row("2", amount=600, timestamp="2026-12-01 23:00:00", city="Mumbai"),
        ])
        out = analyze_transactions(df)
        self.assertEqual(out.loc[out.txn_id == "2", "risk_level"].iloc[0], "High")

    def test_no_rules_means_not_flagged(self):
        out = analyze_transactions(pd.DataFrame([row("1")]))
        self.assertFalse(bool(out.iloc[0]["is_flagged"]))
        self.assertEqual(out.iloc[0]["risk_level"], "None")

    def test_missing_column_rejected(self):
        df = pd.DataFrame([row("1")]).drop(columns=["home_city"])
        with self.assertRaises(TransactionDataError):
            validate_transactions(df)

    def test_empty_invalid_amount_and_duplicate_id_rejected(self):
        with self.assertRaises(TransactionDataError):
            validate_transactions(pd.DataFrame())
        bad_amount = pd.DataFrame([row("1", amount="not-a-number")])
        with self.assertRaises(TransactionDataError):
            validate_transactions(bad_amount)
        duplicate = pd.DataFrame([row("1"), row("1", customer_id="C002")])
        with self.assertRaises(TransactionDataError):
            validate_transactions(duplicate)

if __name__ == "__main__":
    unittest.main()
