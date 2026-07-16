#!/usr/bin/env python3
"""
validate.py — Integration Tester / QA Agent skeleton.

Join the Data Scientist's validation sample to the PM's ground-truth verdicts,
measure whether each signal predicts reality, and write feedback (machine-readable
summary + human-readable FINDINGS.md + false positives).

See prompts/03_integration_tester_agent.md.
"""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd


def load(sample_path: str, oracle_path: str) -> pd.DataFrame:
    sample = pd.read_csv(sample_path)
    oracle = pd.read_csv(oracle_path)[["id", "verdict", "viable"]]
    return sample.merge(oracle, on="id", how="left")


def signal_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("signal_")]


def evaluate(df: pd.DataFrame) -> dict:
    verdicted = df[df["verdict"].isin(["hit", "miss"])].copy()
    is_hit = verdicted["verdict"].eq("hit")
    n_hits = int(is_hit.sum())
    base = round(float(is_hit.mean()), 3) if len(verdicted) else 0.0

    precision, recall, deltas = {}, {}, {}
    for col in signal_columns(verdicted):
        fired = verdicted[verdicted[col] == True]                    # noqa: E712
        tp = int(is_hit.loc[fired.index].sum())
        precision[col] = round(tp / len(fired), 3) if len(fired) else 0.0
        recall[col] = round(tp / n_hits, 3) if n_hits else 0.0
        # >0 → raise weight; ~0 → weakest (precision near base rate)
        deltas[col] = round(precision[col] - base, 2)

    hit_rate_by_tier = {k: round(float(v), 3) for k, v in
                        verdicted.assign(_h=is_hit).groupby("tier")["_h"].mean().items()}
    control = verdicted[verdicted["sample_cohort"] == "control"]
    ctrl_base = float(is_hit.loc[control.index].mean()) if len(control) else float("nan")
    lift_by_tier = {t: (round(r / ctrl_base, 2) if ctrl_base else None)
                    for t, r in hit_rate_by_tier.items()}

    targets = verdicted[verdicted["sample_cohort"] == "target"]
    fp_rate = round(float(targets["verdict"].eq("miss").mean()), 3) if len(targets) else 0.0

    return {
        "n_scored": int(len(df)),
        "n_verdicted": int(len(verdicted)),
        "population_base_rate": base,
        "hit_rate_by_tier": hit_rate_by_tier,
        "lift_by_tier": lift_by_tier,
        "signal_precision": precision,
        "signal_recall": recall,
        "false_positive_rate": fp_rate,
        "suggested_signal_deltas": deltas,
        "notes": _headline(precision, base),
    }


def _headline(precision: dict, base: float) -> str:
    ranked = sorted(precision.items(), key=lambda kv: kv[1], reverse=True)
    if not ranked:
        return "no signals evaluated"
    strong = ranked[0][0].removeprefix("signal_")
    weak = ranked[-1][0].removeprefix("signal_")
    return f"strongest signal: {strong}; weakest: {weak} (precision nearest base rate {base})"


def _findings_md(s: dict) -> str:
    prec = sorted(s["signal_precision"].items(), key=lambda kv: kv[1], reverse=True)
    L = ["# QA Findings", ""]
    L += [f"- **Coverage:** {s['n_verdicted']}/{s['n_scored']} candidates received a ground-truth verdict.",
          f"- **Population base hit-rate:** {s['population_base_rate']:.1%}.",
          f"- **Top-tier false-positive rate:** {s['false_positive_rate']:.1%}.", ""]
    L += ["## Lift by tier"]
    L += [f"- {t}: {l}× the control base rate" for t, l in s["lift_by_tier"].items()]
    L += ["", "## Signal precision (strongest first)"]
    L += [f"- {n.removeprefix('signal_')}: {p}" for n, p in prec]
    if len(prec) >= 2:
        s1, s2 = prec[0][0].removeprefix("signal_"), prec[1][0].removeprefix("signal_")
        wname, wp = prec[-1][0].removeprefix("signal_"), prec[-1][1]
        L += ["", "## Top-3 retune recommendations",
              f"1. Raise the weight of **{s1}** and **{s2}** — the strongest predictors.",
              f"2. Reconsider **{wname}** — precision {wp} is closest to the base rate; de-weight, then drop if it stays weak next round.",
              "3. Keep the count-based tiering — top-tier lift is the headline result."]
    return "\n".join(L) + "\n"


def write_feedback(summary: dict, df: pd.DataFrame, out_dir: str) -> None:
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "feedback_summary.json").write_text(json.dumps(summary, indent=2))
    (out / "FINDINGS.md").write_text(_findings_md(summary))
    fp = df[(df["sample_cohort"] == "target") & (df["verdict"] == "miss")]
    fp.to_csv(out / "false_positives.csv", index=False)


if __name__ == "__main__":
    raise SystemExit("TODO: load(sample, oracle) -> evaluate -> write_feedback('feedback/').")
