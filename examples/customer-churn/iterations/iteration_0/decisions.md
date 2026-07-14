# Iteration 0 — decisions

Human orchestrator's calls on the QA Agent's recommendations. Each becomes a change (or
not) in `iteration_1/`.

- **Lean on `seat_underuse` (precision 0.79) and `usage_drop` (0.71)** → ACCEPTED. The two
  strongest signals — raise their weights to ~1.4 in iteration_1.
- **`ticket_anomaly` is a red herring (0.52, ~base rate 0.41)** → PARTIAL. Don't remove yet;
  halve its weight and re-check next round. (It was planted as noise in the synthetic data,
  and QA correctly caught it.)
- **`below_cohort` is moderate (0.59)** → ACCEPTED as-is. Keep at weight 1.0.
- **Tiering holds** — Critical churns at 2.6× the control base, monotonic down to Low. No
  change to the count-based tiering.

**Result:** freeze this folder; open `iteration_1/` with the reweighting above.
