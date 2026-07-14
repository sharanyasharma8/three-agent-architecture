#!/usr/bin/env python3
"""
generate_data.py — synthetic SaaS accounts for the churn demo.

Writes two INDEPENDENT artifacts (the whole point of the pattern):
  data/accounts.csv        — usage features the Data Scientist Agent scores on
  data/billing_events.csv  — the ground-truth churn outcome the PM Agent reads

Churn is generated from the SAME conditions the Data Scientist's signals detect
(big usage drop, seat under-use, below-cohort usage) so those signals come out
predictive — and deliberately NOT from support-ticket anomalies, so QA correctly
finds that signal to be a red herring.
"""
import numpy as np
import pandas as pd
from pathlib import Path

RNG = np.random.default_rng(7)
N = 3000
DATA = Path(__file__).parent / "data"


def main():
    DATA.mkdir(exist_ok=True)
    tiers = RNG.choice(["starter", "pro", "enterprise"], size=N, p=[0.5, 0.35, 0.15])
    seats_licensed = np.where(tiers == "starter", RNG.integers(1, 6, N),
                     np.where(tiers == "pro", RNG.integers(5, 26, N), RNG.integers(25, 200, N)))

    # utilization: a healthy majority + a genuine low-usage minority
    low = RNG.random(N) < 0.3
    utilization = np.where(low, RNG.beta(2, 6, N), RNG.beta(6, 2, N)).clip(0.05, 1.0)
    seats_active = np.maximum(1, (seats_licensed * utilization)).astype(int)

    usage_days_prior = RNG.integers(4, 31, N)
    drop_frac = RNG.beta(1.5, 4, N).clip(0, 0.95)
    usage_days_now = np.maximum(0, (usage_days_prior * (1 - drop_frac))).astype(int)

    support_tickets = RNG.poisson(2, N)
    feature_usage = np.clip(RNG.normal(60, 20, N), 0, 100)
    # ticket anomalies UNRELATED to churn (the red herring)
    support_tickets[RNG.choice(N, 200, replace=False)] += RNG.integers(15, 40, 200)

    # --- the conditions the signals will detect ---
    usage_per_seat = usage_days_now / np.maximum(seats_licensed, 1)
    cohort_med = pd.Series(usage_per_seat).groupby(pd.Series(tiers)).transform("median").to_numpy()
    big_drop = drop_frac > 0.40
    low_util = utilization < 0.30
    below_cohort = usage_per_seat < 0.60 * cohort_med

    # churn driven by exactly those conditions (+ noise); tickets play no role
    logit = (-1.8 + 2.6 * big_drop + 2.4 * low_util + 1.1 * below_cohort
             + RNG.normal(0, 0.4, N))
    churned = (RNG.random(N) < 1 / (1 + np.exp(-logit))).astype(int)

    ids = [f"ACC-{i:05d}" for i in range(N)]
    pd.DataFrame({
        "id": ids, "plan_tier": tiers,
        "seats_licensed": seats_licensed, "seats_active": seats_active,
        "usage_days_now": usage_days_now, "usage_days_prior": usage_days_prior,
        "support_tickets": support_tickets, "feature_usage_score": feature_usage.round(1),
    }).to_csv(DATA / "accounts.csv", index=False)

    pd.DataFrame({"id": ids, "churned_90d": churned}).to_csv(DATA / "billing_events.csv", index=False)
    print(f"wrote {N} accounts  (churn rate {churned.mean():.1%})  -> {DATA}/")


if __name__ == "__main__":
    main()
