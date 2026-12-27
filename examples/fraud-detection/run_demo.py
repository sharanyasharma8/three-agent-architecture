#!/usr/bin/env python3
"""Run the transaction-fraud example through the DS -> PM -> QA loop."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from templates.scorer import (  # noqa: E402
    ScorerConfig,
    build_validation_sample,
    score,
    signal_peer_comparison,
    signal_temporal_change,
)
from templates import validate  # noqa: E402

DATA = Path(__file__).parent / "data"
OUT = Path(__file__).parent / "output"


def data_scientist(transactions: pd.DataFrame) -> pd.DataFrame:
    """Build interpretable fraud signals without reading the label export."""
    df = transactions.copy()
    df["id"] = df["transaction_id"]
    df["amount_to_account_avg"] = (
        df["amount"] / df["account_avg_amount"].clip(lower=1)
    )

    anomaly_features = pd.DataFrame(
        {
            "log_amount": np.log1p(df["amount"]),
            "transactions_last_hour": df["transactions_last_hour"],
            "geo_mismatch": df["geo_mismatch"],
            "log_device_age": np.log1p(df["device_age_days"]),
        },
        index=df.index,
    )
    anomaly_flags = (
        IsolationForest(contamination=0.08, random_state=42)
        .fit_predict(anomaly_features)
        == -1
    )

    signals = {
        "peer_amount": signal_peer_comparison(
            df, cohort_col="merchant_category", value_col="amount"
        ),
        "global_anomaly": pd.Series(anomaly_flags, index=df.index),
        "velocity_surge": signal_temporal_change(
            df,
            now_col="transactions_last_hour",
            prior_col="baseline_hourly_transactions",
            pct=150,
        ),
        "spend_ratio": df["amount_to_account_avg"] >= 4,
    }

    config = ScorerConfig(
        weights={
            "peer_amount": 1.0,
            "global_anomaly": 1.0,
            "velocity_surge": 1.0,
            "spend_ratio": 1.0,
        },
        tier_names=("Low", "Watch", "Elevated", "High", "Critical"),
    )
    scored = score(df, signals, config)
    return build_validation_sample(
        scored, n_targets=300, n_controls=150, seed=42
    )


def product_manager(sample: pd.DataFrame) -> pd.DataFrame:
    """Read the separate label export as the independent ground-truth source."""
    labels = pd.read_csv(DATA / "fraud_labels.csv")
    joined = sample[["id"]].merge(
        labels, left_on="id", right_on="transaction_id",
        how="left", validate="one_to_one"
    )
    return pd.DataFrame(
        {
            "id": joined["id"],
            "verdict": joined["confirmed_fraud"].map(
                {1: "hit", 0: "miss"}
            ).fillna("unknown"),
            "viable": joined["confirmed_fraud"].eq(1),
        }
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    transactions = pd.read_csv(DATA / "transactions.csv")

    sample = data_scientist(transactions)
    sample.to_csv(OUT / "validation_sample.csv", index=False)
    product_manager(sample).to_csv(OUT / "oracle_output.csv", index=False)

    joined = validate.load(
        OUT / "validation_sample.csv", OUT / "oracle_output.csv"
    )
    summary = validate.evaluate(joined)
    validate.write_feedback(summary, joined, OUT / "feedback")

    print("=== QA findings ===")
    print(
        f"coverage: {summary['n_verdicted']}/{summary['n_scored']} "
        "candidates received a verdict"
    )
    print("fraud rate by tier:", summary["hit_rate_by_tier"])
    print("lift by tier:", summary["lift_by_tier"])
    print("signal precision:", summary["signal_precision"])
    print("false-positive rate:", summary["false_positive_rate"])
    print(f"feedback written to {OUT / 'feedback'}/")


if __name__ == "__main__":
    main()
