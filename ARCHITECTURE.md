# Architecture

The deep version of the pattern: roles, interfaces, the loop, and the guardrails that
keep it honest.

## Roles and responsibilities

### Product Manager Agent — the ground-truth oracle
The voice of the real world. It connects to an authoritative external source (an API, a
labeled dataset, a system of record, or a human adjudication queue) and, for any
candidate, returns an **independent verdict**: a truth value, a confidence, and a
yes/no on whether the candidate is a genuine hit.

- **Input:** a list of candidates (the QA Agent hands these over).
- **Output:** `oracle_output` rows — `{id, truth_value, confidence, verdict, viable, review_needed, notes}`.
- **Rules:** never fabricate. If the source has no answer for a candidate, mark it
  `verdict = "unknown"` and move on. Be batchable.

### Data Scientist Agent — the model builder
Turns raw data into a ranked, tiered candidate list using a **small number of
independent, interpretable signals**. Interpretability is not optional: each signal must
map to a reason a human can state out loud.

- **Input:** the raw domain dataset.
- **Output:** ranked candidates (`candidate` rows) **plus** a `validation_sample` — the
  top-N candidates + a stratified set of lower-tier **controls** — for the QA Agent.
- **Method:** see *Signal archetypes* below.

### Integration Tester / QA Agent — the validator
The neutral referee. Joins the Data Scientist's candidates to the PM's ground truth and
measures whether the signals actually predict reality.

- **Input:** the `validation_sample` + the PM's `oracle_output`.
- **Output:** `feedback` — per-signal precision/recall, lift by tier, false-positive rate,
  false-positive/negative lists, and concrete retune recommendations.
- **Guards:** enforces the leakage rule and the group split (below).

### AutoML Research Agent — the challenger (optional, add later)
An agentic AutoML loop (pattern adapted from `karpathy/autoresearch`): it edits a training
script, runs a fixed-budget experiment, scores it on the **label derived from the PM's
ground truth**, keeps improvements, and iterates. The QA Agent then races this challenger
head-to-head against the Data Scientist's champion.

- **Hard dependency:** the label. The loop optimizes a metric, and the metric needs a
  ground-truth label — so the three-agent loop must run *first* to produce it.
- **Compute:** modest — tabular models train in seconds; a small cloud GPU or even CPU is
  plenty. The real cost is the driving LLM's tokens, not compute.

## Signal archetypes (the Data Scientist's toolkit)

Don't invent signals from scratch — instantiate these archetypes for your domain. Each
maps to a stated reason, which satisfies the interpretability constraint.

| Archetype | What it catches | Typical technique |
|---|---|---|
| **Peer comparison / unequal treatment** | candidate is an outlier *within its natural cohort* | group by a cohort key, compute a per-group norm (median), flag outliers via `DBSCAN` or IQR/z-score on the ratio |
| **Global anomaly** | candidate is an outlier vs the *whole population* | `K-Means` + `Isolation Forest` |
| **Temporal change** | an abnormal jump/drop over time | period-over-period delta, gated by a baseline/trend |
| **Ratio / threshold** | a domain ratio crosses a defensible line | direct rule with a documented threshold |

Combine fired signals into a composite score for ranking, but **tier by the *number* of
signals that fire** (e.g. all fire = top tier). Count-based tiers are more robust and more
explainable than a single opaque score.

## The guardrails (why the results are trustworthy)

- **Independent oracle / no leakage.** The label the DS and AutoML agents optimize must
  come from the PM's *independent* source — never re-derived from the same features the
  signals use.
- **Locked holdout.** Reserve a final test set the AutoML Research Agent never sees.
  Running ~100 experiments against one validation set will overfit *that set*.
- **Group split.** Split train/test by a natural group (cohort, site, region, time
  period) to test generalization, not memorization.
- **Champion/challenger parity.** The challenger is scored on the *same* held-out sample
  as the champion — apples to apples.

## File contracts and isolation

Agents share **only files**, validated against [`contracts/`](contracts/):
`candidate` → `validation_sample` → `oracle_output` → `feedback` → `response`. A full
worked example of the hand-offs and the human relay is in
[`COMMUNICATION.md`](COMMUNICATION.md).

**Golden rule:** each agent owns only its own working folder and touches nothing else
except via these shared files. The human orchestrator carries files between sessions,
reviews recommendations, and decides what gets implemented.

Every round of the loop is recorded as a frozen, self-contained `iteration_N/` folder —
inputs, outputs, metrics, and the human's accept/reject decisions — so the whole process is
reproducible and auditable. The full convention (folder anatomy, `manifest.json`,
`decisions.md`, the copy-never-modify rule) is specified in [`ITERATIONS.md`](ITERATIONS.md).
