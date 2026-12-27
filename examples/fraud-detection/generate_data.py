#!/usr/bin/env python3
"""Generate synthetic transactions and an independent fraud-label export."""

from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(17)
N_TRANSACTIONS = 5000
N_ACCOUNTS = 1000
DATA = Path(__file__).parent / "data"


def main():
    DATA.mkdir(parents=True, exist_ok=True)

    confirmed_fraud = RNG.random(N_TRANSACTIONS) < 0.07
    fraud_type = RNG.choice(
        ["account_takeover", "card_testing", "geo_abuse"],
        size=N_TRANSACTIONS,
        p=[0.45, 0.30, 0.25],
    )

    merchant_category = RNG.choice(
        ["grocery", "electronics", "travel", "fuel", "food"],
        size=N_TRANSACTIONS,
        p=[0.28, 0.18, 0.12, 0.17, 0.25],
    )
    account_avg_by_account = RNG.lognormal(3.5, 0.55, N_ACCOUNTS)
    account_index = RNG.integers(0, N_ACCOUNTS, size=N_TRANSACTIONS)
    account_avg_amount = account_avg_by_account[account_index]

    amount = RNG.lognormal(3.4, 0.65, N_TRANSACTIONS)
    high_value_fraud = confirmed_fraud & (fraud_type != "card_testing")
    card_testing = confirmed_fraud & (fraud_type == "card_testing")
    amount[high_value_fraud] = RNG.lognormal(4.9, 0.7, high_value_fraud.sum())
    amount[card_testing] = RNG.lognormal(2.1, 0.35, card_testing.sum())

    baseline_hourly_transactions = RNG.poisson(1.7, N_TRANSACTIONS) + 1
    transactions_last_hour = RNG.poisson(1.8, N_TRANSACTIONS) + 1
    transactions_last_hour[confirmed_fraud] = (
        RNG.poisson(7.0, confirmed_fraud.sum()) + 3
    )

    geo_mismatch = RNG.binomial(
        1, np.where(confirmed_fraud, 0.58, 0.025), N_TRANSACTIONS
    )
    device_age_days = np.where(
        confirmed_fraud,
        RNG.exponential(12, N_TRANSACTIONS),
        RNG.exponential(180, N_TRANSACTIONS),
    ).clip(0, 900)

    transactions = pd.DataFrame(
        {
            "transaction_id": [f"TX-{i:06d}" for i in range(N_TRANSACTIONS)],
            "account_id": [f"AC-{i:05d}" for i in account_index],
            "merchant_category": merchant_category,
            "amount": amount.round(2),
            "account_avg_amount": account_avg_amount.round(2),
            "transactions_last_hour": transactions_last_hour,
            "baseline_hourly_transactions": baseline_hourly_transactions,
            "geo_mismatch": geo_mismatch,
            "device_age_days": device_age_days.round(1),
        }
    )
    labels = pd.DataFrame(
        {
            "transaction_id": transactions["transaction_id"],
            "confirmed_fraud": confirmed_fraud.astype(int),
        }
    )

    transactions.to_csv(DATA / "transactions.csv", index=False)
    labels.to_csv(DATA / "fraud_labels.csv", index=False)
    print(
        f"Wrote {len(transactions):,} transactions "
        f"({confirmed_fraud.mean():.1%} fraud) to {DATA}/"
    )


if __name__ == "__main__":
    main()
