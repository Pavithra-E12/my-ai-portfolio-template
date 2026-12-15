"""Pandas-only transaction validation and suspicious-activity rules."""
from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = [
    "txn_id", "customer_id", "timestamp", "amount",
    "merchant_category", "city", "home_city",
]

RULE_AMOUNT = "Amount > 5x customer average"
RULE_CITY = "Transaction city differs from home city"
RULE_NIGHT = "Night-time purchase (22:00–06:00)"
RULE_COLUMNS = [RULE_AMOUNT, RULE_CITY, RULE_NIGHT]


class TransactionDataError(ValueError):
    """Raised when an uploaded transaction CSV is invalid."""


def validate_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Validate required columns and clean safe data types without changing row count."""
    if df is None or df.empty:
        raise TransactionDataError("The CSV is empty. Upload a file containing transaction rows.")
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise TransactionDataError("Missing required column(s): " + ", ".join(missing))
    result = df.copy()
    if result[REQUIRED_COLUMNS].isna().any().any():
        bad = result[REQUIRED_COLUMNS].columns[result[REQUIRED_COLUMNS].isna().any()].tolist()
        raise TransactionDataError("Required fields contain blank values: " + ", ".join(bad))
    if result["txn_id"].astype(str).str.strip().eq("").any():
        raise TransactionDataError("txn_id cannot be blank.")
    if result["txn_id"].astype(str).duplicated().any():
        raise TransactionDataError("txn_id values must be unique.")
    result["txn_id"] = result["txn_id"].astype(str)
    result["customer_id"] = result["customer_id"].astype(str)
    result["timestamp"] = pd.to_datetime(result["timestamp"], errors="coerce")
    if result["timestamp"].isna().any():
        raise TransactionDataError("Some timestamp values are invalid. Use a date/time such as 2026-12-01 14:30:00.")
    result["amount"] = pd.to_numeric(result["amount"], errors="coerce")
    if result["amount"].isna().any() or (result["amount"] < 0).any():
        raise TransactionDataError("amount must contain valid non-negative numeric values.")
    for column in ["merchant_category", "city", "home_city"]:
        result[column] = result[column].astype(str).str.strip()
        if result[column].eq("").any():
            raise TransactionDataError(f"{column} cannot be blank.")
    return result


def analyze_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply the three assignment rules with pandas.

    Amount comparison uses the customer's average of OTHER transactions in the
    uploaded file (leave-one-out mean). For a customer with one transaction,
    the baseline is that transaction's own amount, so it cannot be > 5x itself.
    A value exactly equal to 5x the baseline is not flagged because the rule
    says 'above' 5x. Night-time is defined as 22:00 inclusive to 06:00 exclusive.
    """
    data = validate_transactions(df)
    result = data.copy()

    grouped_sum = result.groupby("customer_id")["amount"].transform("sum")
    grouped_count = result.groupby("customer_id")["amount"].transform("count")
    other_count = grouped_count - 1
    other_average = (grouped_sum - result["amount"]) / other_count.where(other_count > 0)
    baseline = other_average.fillna(result["amount"])
    result["customer_average_amount"] = baseline
    result[RULE_AMOUNT] = result["amount"] > (5 * baseline)

    city = result["city"].str.casefold().str.strip()
    home = result["home_city"].str.casefold().str.strip()
    result[RULE_CITY] = city.ne(home)

    hour = result["timestamp"].dt.hour
    result[RULE_NIGHT] = (hour >= 22) | (hour < 6)

    result["rules_triggered"] = result[RULE_COLUMNS].apply(
        lambda row: [rule for rule in RULE_COLUMNS if bool(row[rule])], axis=1
    )
    result["rule_count"] = result[RULE_COLUMNS].sum(axis=1).astype(int)
    result["risk_level"] = pd.cut(
        result["rule_count"],
        bins=[-1, 0, 1, 2, 3],
        labels=["None", "Low", "Medium", "High"],
    ).astype(str)
    result["is_flagged"] = result["rule_count"] > 0
    return result


def flagged_count(df: pd.DataFrame) -> int:
    """Convenience helper used by tests and the UI invariant check."""
    return int(df["is_flagged"].sum())
