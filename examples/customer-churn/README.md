# Worked Example — SaaS Customer Churn

A fully mapped, non-sensitive example so you can see how *specific* the filled-in
templates get. The goal: identify accounts about to churn, early enough to run a save-play
— and prove the model is actually right before trusting it.

## The four roles, instantiated

| Agent | In this example |
|---|---|
| **Product Manager Agent** (oracle) | Reads the **billing system's subscription-events export**. Verdict per account: did it actually cancel within 90 days? `hit` = churned, `miss` = still active, `unknown` = account merged/deleted before the horizon. Independent of the product-usage features below. |
| **Data Scientist Agent** (model) | Engineers 4 interpretable signals from product-usage data → a tiered at-risk list. |
| **QA Agent** (validator) | Joins the at-risk list to the billing verdicts; measures which signals actually predict churn. |
| **AutoML Research Agent** (challenger) | Later: `xgboost` search over the same usage features → churn label; raced vs the Data Scientist. |

## The Data Scientist's signals (archetypes → churn)

| Signal | Archetype | Concrete rule |
|---|---|---|
| `usage_drop` | temporal change | 30-day active-days dropped **>40%** vs the prior 30 days |
| `below_cohort` | peer comparison | usage-per-seat far below the account's **plan-tier** cohort median (`DBSCAN` on the ratio) |
| `ticket_anomaly` | global anomaly | outlier in a (support-tickets, feature-usage) space (`Isolation Forest`) |
| `seat_underuse` | ratio / threshold | `seats_active / seats_licensed < 0.3` |

**Tiers by count:** all 4 fire = `Critical`, 3 = `High`, 2 = `Medium`, ≤1 = `Low`.
**Sample to QA:** 500 top-tier accounts + 200 lower-tier controls.

## Run it

```bash
pip install -r requirements.txt
python generate_data.py     # writes synthetic data/accounts.csv + data/billing_events.csv
python run_demo.py          # runs the full DS → PM → QA loop, prints QA findings
```

## What the loop actually produces (real output from `run_demo.py`)

QA's findings on the synthetic data — the signals separate churners cleanly:

- **Hit-rate by tier:** Critical **94%** · High **69%** · Medium **43%** · Low **13%** — monotonic.
- **Lift:** the top tier churns at **~2.6×** the control base rate → the tiering holds.
- **Signal precision:** `seat_underuse` **0.79** and `usage_drop` **0.71** (strong),
  `below_cohort` **0.59** (medium), `ticket_anomaly` **0.52** (weakest — the planted red
  herring, ~base rate).
- **QA's retune recommendation:** lean on `seat_underuse` + `usage_drop`; drop or tighten
  `ticket_anomaly`. The Data Scientist Agent then retunes, re-runs, and the loop repeats.

(Numbers are from a fixed seed; they'll shift if you change the generator.)

## Why churn is the reference example

It exercises **all four roles**, needs **no sensitive data** (use synthetic accounts), has
an obviously **independent oracle** (billing ≠ product-usage features), and everyone
understands it. Swap in your own domain by editing the four templates in `prompts/`.
