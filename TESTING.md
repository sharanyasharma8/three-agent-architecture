# Reviewer's Guide — Test It in 5 Minutes

Hi 👋 — thanks for kicking the tires. This walks you through running the framework's
worked example and, more importantly, **how to convince yourself the architecture actually
does something**, not just prints numbers. No API keys, no data to supply — it's fully
self-contained on synthetic data.

**What you're evaluating:** a pattern where separate AI agents collaborate to build *and
validate* a candidate-ranking model — a **Data Scientist** builds signals, a **Product
Manager** provides independent ground truth, and a **QA** agent checks whether the signals
actually predict reality. The example runs that loop end to end.

---

## 1. Get the code

If you've been added as a collaborator:
```bash
git clone https://github.com/smandalika/three-agent-architecture
cd three-agent-architecture
```
(If you got a zip instead, unzip it and `cd` in — skip to step 2.)

**Prereqs:** Python 3.10+ and `pip`. That's it.

## 2. Run the example

```bash
cd examples/customer-churn
pip install -r requirements.txt        # pandas, numpy, scikit-learn
python generate_data.py                # makes synthetic SaaS accounts
python run_demo.py                     # runs the full Data Scientist → PM → QA loop
```

## 3. What you should see (it's deterministic — these exact numbers)

```
=== QA Agent findings ===
coverage: 208/208 verdicted
hit-rate by tier: {'Critical': 0.938, 'High': 0.688, 'Low': 0.13, 'Medium': 0.426}
lift by tier:     {'Critical': 2.64, 'High': 1.94, 'Low': 0.37, 'Medium': 1.2}
signal precision: {'signal_usage_drop': 0.714, 'signal_below_cohort': 0.586,
                   'signal_ticket_anomaly': 0.519, 'signal_seat_underuse': 0.787}
```

It's seed-fixed, so you should get **exactly** this. If you do, everything wired up.

## 4. How to read it — and why it validates the architecture

The scenario: identify SaaS accounts about to cancel. The **Data Scientist agent** built 4
interpretable signals; the **Product Manager agent** looked up who *actually* churned (from
a separate billing file it never shares with the scorer); the **QA agent** measured whether
the signals predicted the truth. Three things to notice:

1. **The tiers separate cleanly.** `Critical` accounts churn at **94%** vs `Low` at **13%** —
   the model genuinely ranks risk, not noise. The top tier churns at **2.64× the base rate**.

2. **The QA agent catches a planted trap — this is the key "aha".** One signal
   (`ticket_anomaly`) was *deliberately built to be useless* — it flags accounts by
   support-ticket weirdness that has **nothing to do with churn** in the synthetic data. Look
   at the precision: it's **0.52**, near the base rate, and dead last. **The QA loop correctly
   exposes it as a red herring.** That's the whole point — the architecture doesn't just build
   a model, it independently *validates* which parts of it are real.

3. **No leakage.** The scorer used *usage* features (`data/accounts.csv`); the ground truth
   came from a *separate* billing file (`data/billing_events.csv`). The validation is against
   an independent source — not the same data the signals were built from.

## 5. Open the artifacts (the loop's paper trail)

```
examples/customer-churn/output/
├── validation_sample.csv        # what the Data Scientist handed to QA
├── oracle_output.csv            # the Product Manager's independent verdicts
└── feedback/
    ├── FINDINGS.md              # QA's human-readable report + top-3 retune recommendations
    ├── feedback_summary.json    # machine-readable: precision, lift, suggested weight changes
    └── false_positives.csv      # high-ranked accounts that didn't actually churn
```

Open **`output/feedback/FINDINGS.md`** — that's the QA agent telling the Data Scientist what
to fix (raise the strong signals, drop the red herring). That feedback → response → next-round
flow is the reproducible loop. See `COMMUNICATION.md` (how the agents hand off) and
`ITERATIONS.md` (how each round is recorded) for the full picture.

## 6. Kick the tires (optional but convincing)

Want proof the QA agent tracks *reality* and isn't just repeating a hardcoded story? **Make
the red herring real** and watch its verdict change.

In `generate_data.py`, find the churn line:
```python
    logit = (-1.8 + 2.6 * big_drop + 2.4 * low_util + 1.1 * below_cohort
             + RNG.normal(0, 0.4, N))
```
Add a real dependence on the ticket anomaly:
```python
    logit = (-1.8 + 2.6 * big_drop + 2.4 * low_util + 1.1 * below_cohort
             + 2.0 * (support_tickets > 14)          # <-- now tickets DO drive churn
             + RNG.normal(0, 0.4, N))
```
Re-run `python generate_data.py && python run_demo.py`. You'll see `ticket_anomaly`'s
precision **jump** — the QA agent now reports it as a genuine signal. It's reading the data,
not a script. (Revert the change to get the original result back.)

## 7. The reviewer's checklist

- [ ] It ran on a clean machine with just `requirements.txt`.
- [ ] The tiers separate (Critical ≫ Low) — the model ranks meaningfully.
- [ ] The QA agent flagged the planted red-herring signal as weak.
- [ ] Ground truth came from an independent source (no leakage).
- [ ] `FINDINGS.md` reads like a real QA report with actionable retunes.
- [ ] The tire-kick experiment changed QA's verdict when I changed the data.

If those hold, the architecture does what it claims: **build a model, then independently
prove which parts of it are real, in a reproducible loop.**

## Troubleshooting

- **`python: command not found`** → try `python3` (and `pip3`). Needs 3.10+.
- **Clone fails (403/404)** → the repo is private; you need to be added as a collaborator.
- **Anything else** → note the error and send it back; that's exactly the kind of feedback
  we want before going public.

Thanks for reviewing! 🙏


## Automated regression in GitHub Actions

The Agent and Model Regression workflow repeats the deterministic customer-churn
demo on changes to templates, contracts, prompts and example code. It compares
the resulting QA metrics with the baseline in
evaluation/customer-churn-baseline.json:

- exact validation sample coverage;
- hit-rate by risk tier;
- per-signal precision within a 0.05 absolute tolerance;
- the planted ticket-anomaly signal must remain weaker than the other signals.

The workflow retains the validation sample, independent oracle output and QA
feedback as a 90-day artifact. Re-run it with workflow_dispatch to reproduce
the same check.

The workflow tests the implemented signal and QA pipeline. This repository
still uses human-orchestrated agents and file hand-offs; it does not execute
live LLM calls, compare provider model versions or evaluate prompt outputs.
