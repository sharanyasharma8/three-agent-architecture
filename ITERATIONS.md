# Iterations & Reproducibility

The loop improves the model over rounds. Every round is recorded as a **frozen,
self-contained `iteration_N` folder** — so you can always answer *"what did we run, what
did it score, and why did we change it?"* This is the audit trail, and it's not optional:
it's what turns "we tuned some weights" into a defensible, reproducible process.

## The golden rule

> **Copy, never modify.** Once an `iteration_N` folder is complete, it is frozen. The next
> round reads the prior iteration's feedback and writes a **new** `iteration_(N+1)/`. You
> never edit a finished iteration. Each agent works only in its own workspace and hands off
> via files; the human orchestrator carries files between agents and records the decisions.

## Workspace layout

```
your-project/
├── product-manager-agent/       # PM Agent workspace  (oracle code, .env — gitignored)
├── data-scientist-agent/        # DS Agent workspace  (scorer code, signal config)
├── integration-tester-agent/    # QA Agent workspace  (validator code)
├── automl-research-agent/       # (optional) challenger workspace
└── iterations/                  # the append-only audit trail  ← this file is about here
    ├── iteration_0/             # baseline round (frozen)
    ├── iteration_1/             # next round — NEVER edits iteration_0
    └── iteration_2_new-anomaly-signal/   # optional suffix marks a notable change
```

## Naming convention

- `iteration_0` — the baseline (the Data Scientist's first hand-crafted signals).
- `iteration_1`, `iteration_2`, … — each subsequent tuning round, in order.
- **Optional suffix** for rounds with a notable structural change:
  `iteration_3_new-anomaly-signal`, `iteration_5_automl-champion`. Keep the number first so
  ordering is unambiguous.

## Anatomy of one `iteration_N/` folder

```
iteration_1/
├── manifest.json          # machine-readable record of this round (schema below)
├── candidates/
│   ├── candidates.csv         # DS output: full ranked/tiered list
│   └── validation_sample.csv  # DS output: N targets + M controls (the handoff to QA)
├── oracle/
│   └── oracle_output.csv      # PM output: independent ground-truth verdicts
├── feedback/
│   ├── feedback_summary.json  # QA output: precision/recall, lift, suggested deltas
│   ├── FINDINGS.md            # QA output: human-readable analysis + top-3 retunes
│   └── false_positives.csv    # QA output: high-score-but-miss candidates
└── decisions.md           # HUMAN: which QA recommendations were accepted/rejected + why
```

Everything an outside reviewer needs to reproduce and understand the round lives in this
one folder — inputs, outputs, and the human decision that led to the next round.

## The lifecycle of a round

1. **DS produces** `candidates/` (ranked list + validation sample) using the champion
   config recorded in `manifest.json`.
2. **PM produces** `oracle/oracle_output.csv` — independent verdicts on the sample.
3. **QA produces** `feedback/` — did the signals predict the ground truth? what to retune?
4. **Human decides** — records `decisions.md`: for each QA recommendation, accept / partial
   / reject / defer, with a one-line rationale.
5. **Freeze** `iteration_N/`. Nothing in it changes again.
6. **DS opens `iteration_(N+1)/`**, applies the accepted changes, and the loop repeats.

Stop when the signals validate to your bar (e.g. top-tier lift and per-signal precision
stop improving), or when the AutoML Research Agent's challenger fails to beat the champion.

## `manifest.json` — the record of a round

```json
{
  "iteration": 1,
  "created": "2026-01-15",
  "champion": {
    "signals": ["usage_drop", "below_cohort", "ticket_anomaly", "seat_underuse"],
    "weights": { "usage_drop": 1.0, "below_cohort": 1.0, "ticket_anomaly": 1.0, "seat_underuse": 1.0 },
    "thresholds": { "usage_drop_pct": 40, "seat_underuse_ratio": 0.30 }
  },
  "sample": { "n_targets": 300, "n_controls": 200, "seed": 42, "sample_id": "vs_2026-01-15" },
  "metrics": {
    "coverage": "208/208",
    "lift_by_tier": { "Critical": 2.64, "High": 1.94, "Medium": 1.2, "Low": 0.37 },
    "signal_precision": { "seat_underuse": 0.79, "usage_drop": 0.71, "below_cohort": 0.59, "ticket_anomaly": 0.52 }
  },
  "challenger": null,
  "provenance": { "code_commit": "<git sha>", "data_snapshot": "<id or date>" },
  "next": "iteration_2 — raise usage_drop/seat_underuse weights, drop ticket_anomaly"
}
```

When the AutoML Research Agent runs, `challenger` records the head-to-head:
`{"model": "xgboost", "metric": "auc", "champion": 0.71, "challenger": 0.78, "verdict": "adopt"}`.

## `decisions.md` — the human's log (closes the loop)

For each QA recommendation, one line: the call and the reason. This is the difference
between "the model drifted" and "here's exactly who changed what, when, and why."

```markdown
# Iteration 1 — decisions

- **Raise `usage_drop` weight (0.71 precision)** → ACCEPTED. Strongest signal; bump to 1.4 in iteration_2.
- **Drop `ticket_anomaly` (0.52, ~base rate)** → PARTIAL. Keep but halve its weight; re-check next round before removing.
- **Add a tenure signal** → DEFERRED. Need tenure data wired into the DS source first.
- **Loosen `seat_underuse` threshold to 0.4** → REJECTED. Would pull in too many healthy accounts (see false_positives.csv).
```

## A word on data & PII

In real projects the `candidates/`, `oracle/`, and `false_positives.csv` files contain
row-level records — often PII. **Decide deliberately what to commit.** A common split:
track `manifest.json`, `FINDINGS.md`, and `decisions.md` (the reproducible summary + audit),
and gitignore the raw row-level files. The `manifest.json` + git commit sha are enough to
regenerate the rest.

## Example

A filled-in `iteration_0/` (from the synthetic churn demo) lives at
[`examples/customer-churn/iterations/iteration_0/`](examples/customer-churn/iterations/iteration_0/).
