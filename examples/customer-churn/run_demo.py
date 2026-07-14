#!/usr/bin/env python3
"""
run_demo.py — the full three-agent loop on synthetic churn data.

Data Scientist Agent  → signals + validation sample
Product Manager Agent → independent ground-truth verdicts (from billing)
QA Agent              → precision / lift / retune recommendations

Reuses the framework helpers in ../../templates/. Run:
    python generate_data.py && python run_demo.py
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.ensemble import IsolationForest

# make the repo-root `templates` package importable
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from templates.scorer import (                       # noqa: E402
    ScorerConfig, score, build_validation_sample, signal_temporal_change,
)
from templates import validate                        # noqa: E402

DATA = Path(__file__).parent / "data"
OUT = Path(__file__).parent / "output"


def data_scientist(accounts: pd.DataFrame) -> pd.DataFrame:
    """Engineer 4 interpretable signals, score, and build the validation sample."""
    df = accounts.copy()
    df["usage_per_seat"] = df["usage_days_now"] / df["seats_licensed"].clip(lower=1)
    df["utilization"] = df["seats_active"] / df["seats_licensed"].clip(lower=1)

    signals = {
        # temporal change: 30-day usage dropped >40% vs prior
        "usage_drop": signal_temporal_change(df, "usage_days_now", "usage_days_prior", pct=40),
        # peer comparison: usage-per-seat well below the plan-tier cohort median
        "below_cohort": df["usage_per_seat"] < 0.6 * df.groupby("plan_tier")
                        ["usage_per_seat"].transform("median"),
        # global anomaly: IsolationForest on (tickets, feature usage)
        "ticket_anomaly": pd.Series(
            IsolationForest(contamination=0.08, random_state=42)
            .fit_predict(df[["support_tickets", "feature_usage_score"]]) == -1,
            index=df.index),
        # ratio / threshold: seats barely used
        "seat_underuse": df["utilization"] < 0.3,
    }
    cfg = ScorerConfig(weights={"usage_drop": 1, "below_cohort": 1, "ticket_anomaly": 1,
                                "seat_underuse": 1},
                       tier_names=("Low", "Medium", "High", "Critical", "Critical"))
    scored = score(df, signals, cfg)
    return build_validation_sample(scored, n_targets=300, n_controls=200)


def product_manager(sample: pd.DataFrame) -> pd.DataFrame:
    """Oracle: independent lookup into billing (never sees usage features)."""
    billing = pd.read_csv(DATA / "billing_events.csv")
    merged = sample[["id"]].merge(billing, on="id", how="left")
    return pd.DataFrame({
        "id": merged["id"],
        "verdict": merged["churned_90d"].map({1: "hit", 0: "miss"}).fillna("unknown"),
        "viable": merged["churned_90d"] == 1,
    })


def main():
    OUT.mkdir(exist_ok=True)
    accounts = pd.read_csv(DATA / "accounts.csv")

    sample = data_scientist(accounts)
    sample.to_csv(OUT / "validation_sample.csv", index=False)

    product_manager(sample).to_csv(OUT / "oracle_output.csv", index=False)

    df = validate.load(OUT / "validation_sample.csv", OUT / "oracle_output.csv")
    summary = validate.evaluate(df)
    validate.write_feedback(summary, df, OUT / "feedback")

    print("=== QA Agent findings ===")
    print(f"coverage: {summary['n_verdicted']}/{summary['n_scored']} verdicted")
    print("hit-rate by tier:", summary["hit_rate_by_tier"])
    print("lift by tier:    ", summary["lift_by_tier"])
    print("signal precision:", summary["signal_precision"])
    print(f"\nfeedback written -> {OUT/'feedback'}/")


if __name__ == "__main__":
    main()
