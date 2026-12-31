# Three-Agent Architecture

**A reusable pattern for building self-improving, adversarially-validated
candidate-identification systems — with LLM agents playing the roles of a
software team.**

Almost every applied-ML system does the same thing: score raw data → surface a
ranked list of candidates → act on them. Fraud models flag transactions, risk
models flag customers, ops models flag anomalies. The hard part is never the first
model — it's answering two questions honestly:

1. **Is my model actually right?** (not "does it look good on the data it was built from")
2. **How do I make it better without overfitting, leaking, or turning into an unexplainable black box?**

This repo is a set of **prompt templates + contracts** that stand up three (optionally
four) collaborating AI agents to answer exactly that — in *any* domain. You bring the
data and the ground-truth source; the agents do the rest.

---

## Quickstart — see it run (≈30 seconds)

```bash
git clone https://github.com/smandalika/three-agent-architecture
cd three-agent-architecture/examples/customer-churn
pip install -r requirements.txt
python generate_data.py && python run_demo.py
```

You'll see the QA Agent's verdict on a synthetic dataset: the risk tiers separate
monotonically (the top tier churns at ~2.6× the base rate) and the genuinely predictive
signals are told apart from a **planted red-herring signal** — the whole loop, validated end
to end. Full walkthrough in [`examples/customer-churn/`](examples/customer-churn/).

> **Reviewing the project?** Follow [`TESTING.md`](TESTING.md) — a guided 5-minute
> evaluation with the exact expected output and an experiment that proves the loop tracks
> reality, not a hardcoded story.

## The team

Think of it as a small product team, where each member is an AI agent in its own
session. (The word **"Agent"** is in every name on purpose — these are AI agents, and
**you, the human, are the orchestrator** who passes files between them and makes the
calls.)

| Agent | Real-team analogue | Job |
|---|---|---|
| **Product Manager Agent** | connects to the real world | Owns the **ground truth**. Talks to authoritative external sources/APIs and returns an independent verdict on each candidate: *is this actually a hit?* |
| **Data Scientist Agent** | builds the model | Engineers a handful of **interpretable signals** from raw data → a ranked, tiered candidate list. |
| **Integration Tester / QA Agent** | tests the build | Regresses the Data Scientist's signals against the PM's ground truth. Reports precision/recall, lift, false positives/negatives — and how to retune. |
| **AutoML Research Agent** *(optional)* | R&D | Auto-discovers a *challenger* model and races it head-to-head against the Data Scientist. |

## The loop

```
  Data Scientist Agent ── ranked candidates + validation sample ──▶ QA Agent
  Product Manager Agent ── independent ground-truth verdicts ─────▶ QA Agent
  QA Agent ── precision/recall + false-positives + retune advice ─▶ back to DS + PM
  Data Scientist Agent ── retunes signals ── re-runs ────────────▶ new sample … repeat
  (later) AutoML Research Agent ── challenger model ── raced by QA vs the Data Scientist
```

Agents **never call each other directly** — they hand off through files, and the human
carries them. That isolation (the "golden rule") is what keeps each agent's context
clean and every result reproducible.

---

## Three principles (this is the actual IP)

Most in-house ML teams get at least one of these wrong:

1. **Independent oracle.** Never validate signals against the same data they were derived
   from — that's leakage dressed up as accuracy. The Product Manager Agent's ground truth
   must come from an *independent* source.
2. **Interpretability constraint.** Every surfaced candidate must decompose into
   human-readable reasons. Call them reason codes, clinical rationale, or root causes —
   the framework refuses to let a challenger "win" by being unexplainable.
3. **Honest champion/challenger.** A **locked holdout** the challenger never sees, plus a
   **group split** (by cohort/site/region), so "we found a better model" is real, not
   memorized.

---

## How to use it

1. Read [`ARCHITECTURE.md`](ARCHITECTURE.md).
2. Fill in the four plug points for your domain (a `CandidateSource`, an `Oracle`, a
   `Scorer`, and a `label` definition) — skeletons in [`templates/`](templates/).
3. Open a new agent session per role and paste the matching prompt from
   [`prompts/`](prompts/), filling the `{{PLACEHOLDERS}}` with your domain.
4. Run the loop; the human passes files per the [`contracts/`](contracts/) schemas.
5. Record each round as a frozen `iteration_N/` folder — see [`ITERATIONS.md`](ITERATIONS.md)
   for the folder anatomy, `manifest.json`, and `decisions.md` audit-trail convention.

See [`COMMUNICATION.md`](COMMUNICATION.md) for a full worked example of **how the agents talk
to each other** — the file-by-file hand-offs, the human relay, and the feedback round-trip
(QA findings → Data Scientist's accept/reject response → ratification).

See [`examples/customer-churn/`](examples/customer-churn/) for a fully worked, neutral
example that shows how specific the filled-in prompts get.

---

## Automated regression checks

GitHub Actions now runs the seeded customer-churn example when its templates,
contracts, prompts or example code change. The workflow regenerates synthetic
data, executes the Data Scientist → Product Manager → QA hand-off, compares
coverage, tier hit rates and signal precision with a documented baseline, and
checks that the planted ticket-anomaly red herring remains weaker than the
other signals. It uploads the QA hand-off files as a workflow artifact.

This is a deterministic signal/QA regression, not a live LLM model evaluation.
The framework currently uses human-orchestrated agent sessions and file
contracts; CI does not call an external LLM or claim to test prompt behaviour
against a provider model.

**License:** [Apache-2.0](LICENSE). **Status:** early — prompt templates + contracts +
code skeletons, with a runnable [customer-churn example](examples/customer-churn/).
