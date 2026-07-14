# How the Agents Communicate

Agents **never call each other directly.** Each runs in its own session with its own
context, and they talk only by **reading and writing files**. A human (the orchestrator)
is the courier: they copy the output of one agent into the input of the next, review what's
going on, and ratify the decisions. That indirection is a feature — it keeps each agent's
context clean, makes every hand-off inspectable, and gives you a reproducible audit trail.

This doc is the worked example the contracts and ITERATIONS.md only describe abstractly.

## The message flow (one full round)

```
 DATA SCIENTIST            HUMAN (courier)            PRODUCT MANAGER         QA / TESTER
   |                                                                              |
 1 | writes validation_sample.csv                                                 |
   |─────────────────────── copy → integration-tester-agent/input/ ─────────────▶|
   |                                                                        2 needs verdicts
   |                                          candidate id list  ◀──────────────── |
   |                        copy → product-manager-agent/input/  ─▶|               |
   |                                                            3 writes oracle_output.csv
   |                        ◀─ copy → integration-tester-agent/input/              |
   |                                                                   4 join + regress
   |  feedback/  ◀────────── copy → data-scientist-agent/input/ ─────────────────  |
   |                          (and any oracle-quality notes → PM)                  |
 5 | writes response_summary.json (accept/partial/reject/defer)                    |
   |──▶ human ratifies in iterations/iteration_N/decisions.md                      |
 6 | opens iteration_(N+1)/ and applies the accepted changes … loop repeats        |
```

Everything below shows the actual file at each numbered hop, using the churn example.

## Hop 1 — Data Scientist → QA (the candidates)

The DS Agent finishes scoring and writes its hand-off. The human copies it from
`data-scientist-agent/output/` into `integration-tester-agent/input/`.

`validation_sample.csv` (excerpt):
```csv
id,cohort,signals_fired,num_signals,tier,composite_score,sample_cohort
ACC-01847,enterprise,usage_drop+seat_underuse+below_cohort,3,Critical,74.0,target
ACC-00231,pro,usage_drop,1,Medium,22.0,control
```

## Hop 2 — QA → Product Manager (request for ground truth)

QA can't judge anything without truth. It hands the candidate id list to the PM Agent (the
human copies it to `product-manager-agent/input/`). The "message" is just the ids to value.

## Hop 3 — Product Manager → QA (the verdicts)

The PM Agent looks up each id in its independent source and returns verdicts. Human copies
`oracle_output.csv` back to `integration-tester-agent/input/`.

`oracle_output.csv` (excerpt):
```csv
id,truth_value,verdict,viable,confidence
ACC-01847,1,hit,true,1.0
ACC-00231,0,miss,false,1.0
```

## Hop 4 — QA → Data Scientist (the feedback)

QA joins the two, regresses, and writes `feedback/`. Human copies it to
`data-scientist-agent/input/`. (If QA also found the *oracle* suspect — thin coverage,
implausible verdicts — those notes are relayed to the PM Agent too.)

`feedback/feedback_summary.json` (excerpt):
```json
{
  "n_verdicted": 208,
  "lift_by_tier": { "Critical": 2.64, "Medium": 1.2, "Low": 0.37 },
  "signal_precision": { "seat_underuse": 0.79, "usage_drop": 0.71, "ticket_anomaly": 0.52 },
  "suggested_signal_deltas": { "usage_drop": 0.4, "seat_underuse": 0.4, "ticket_anomaly": -0.5 }
}
```

`feedback/FINDINGS.md` (the human-readable version):
```markdown
- seat_underuse (0.79) and usage_drop (0.71) are the strongest — lean on them.
- ticket_anomaly (0.52) ≈ base rate — it's a red herring; drop or de-weight.
- Tiering holds: Critical churns at 2.6× the control base.
```

## Hop 5 — Data Scientist → Human (the response) ← the part people miss

This is the return leg that closes the loop. The DS Agent doesn't silently apply QA's
advice — it **answers each recommendation** (accept / partial / reject / defer) with
reasoning, per `contracts/response.schema.json`. The human then ratifies (or overrides) in
`decisions.md`.

`response_summary.json` (excerpt):
```json
{
  "iteration": 0,
  "responses": [
    { "recommendation": "Raise usage_drop & seat_underuse weights",
      "decision": "accept", "change": "both 1.0 -> 1.4" },
    { "recommendation": "Drop ticket_anomaly",
      "decision": "partial", "rationale": "halve first, confirm next round before removing",
      "change": "ticket_anomaly 1.0 -> 0.5" }
  ],
  "next_iteration": "iteration_1 with reweighting above"
}
```

## Hop 6 — the next round

The DS Agent opens a fresh `iteration_1/`, applies the accepted changes, and re-scores.
`iteration_0/` is frozen forever. The cycle repeats until the signals validate (or the
AutoML Research Agent's challenger stops beating the champion).

## Why relay through a human?

- **Context hygiene** — each agent only ever sees its own inputs, never the others' full
  reasoning, so contexts stay small and focused.
- **Inspectability** — every message is a file on disk you can open, diff, and audit.
- **Control** — the human is a checkpoint before anything is implemented (hop 5). In
  regulated domains this human ratification *is* the compliance step.

Automating the courier later is easy (a script that moves files on a schedule) — but start
with a human in the loop until you trust the round.

## The artifacts, at a glance

| Hop | Producer | File | Contract |
|---|---|---|---|
| 1 | Data Scientist | `validation_sample.csv` | `validation_sample.schema.json` |
| 3 | Product Manager | `oracle_output.csv` | `oracle_output.schema.json` |
| 4 | QA | `feedback_summary.json` + `FINDINGS.md` + `false_positives.csv` | `feedback.schema.json` |
| 5 | Data Scientist | `response_summary.json` | `response.schema.json` |
| 5 | Human | `decisions.md` | (freeform log — see ITERATIONS.md) |
