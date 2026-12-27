# Worked Example — Transaction Fraud Detection

A synthetic transaction-monitoring example that identifies suspicious activity and
checks the resulting signals against a separate fraud-label export. It follows the
same Data Scientist → Product Manager → QA workflow as the customer-churn example.

All records are synthetic. No real payment, account, device, or location data is used.

## The four roles, instantiated

| Role | In this example |
|---|---|
| **Data Scientist Agent** | Builds four interpretable transaction-risk signals and produces a ranked validation sample. |
| **Product Manager Agent** | Reads the independent fraud-label export and returns a verdict for each sampled transaction. |
| **QA Agent** | Measures hit-rate by risk tier, signal precision/recall, lift, and false positives. |
| **AutoML Research Agent** | Not included; the example focuses on the rule-and-signal baseline. |

## Signals

| Signal | Archetype | Rule |
|---|---|---|
| `peer_amount` | Peer comparison | Transaction amount is an outlier within its merchant category. |
| `global_anomaly` | Global anomaly | Isolation Forest flags an unusual combination of amount, velocity, geography, and device age. |
| `velocity_surge` | Temporal change | Recent hourly transaction count differs from the account's baseline by at least 150%. |
| `spend_ratio` | Ratio | Transaction amount is at least four times the account's average amount. |

The signals are intentionally interpretable. A fired signal is retained as a reason
code in the scored candidate list.

## Independent ground truth

`generate_data.py` writes two separate files:

- `data/transactions.csv` contains transaction and account-behaviour features. The
  Data Scientist reads only this file.
- `data/fraud_labels.csv` contains `confirmed_fraud`, the oracle's label. The
  Product Manager reads this file after the validation sample has been selected.

The label is generated from a latent fraud event and is never included in the
Data Scientist's input file.

## Run it

From this directory:

```bash
pip install -r requirements.txt
python generate_data.py
python run_demo.py
```

The run writes the validation sample, oracle output, feedback summary, findings, and
false positives under `output/`. Generated data and output files are ignored by Git.

## Expected behaviour

With the fixed random seed, the highest risk tier should have a substantially higher
fraud rate than the lower tiers. A reference run produces approximately:

- **Critical-tier fraud rate:** about 97%.
- **Control-sample fraud rate:** about 5%.
- **Critical-tier lift:** about 20× the control-sample rate.
- **Top-tier false-positive rate:** about 3%.

Signal precision is reported for the sampled candidates in `output/feedback/FINDINGS.md`.
Exact values can vary with dependency versions.

These figures are illustrative results on synthetic data, not estimates of real-world
fraud performance. The example demonstrates the workflow and evaluation mechanics;
it does not establish that these rules are suitable for production decisions.
