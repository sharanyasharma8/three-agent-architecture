#!/usr/bin/env python3
"""
validate.py — Integration Tester / QA Agent skeleton.

Join the Data Scientist's validation sample to the PM's ground-truth verdicts,
measure whether each signal predicts reality, and write feedback.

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
    verdicted = df[df["verdict"].isin(["hit", "miss"])]
    is_hit = verdicted["verdict"].eq("hit")

    precision = {}
    for col in signal_columns(verdicted):
        fired = verdicted[verdicted[col] == True]              # noqa: E712 (pandas mask)
        precision[col] = round(is_hit[fired.index].mean(), 3) if len(fired) else None

    hit_rate_by_tier = (verdicted.assign(_hit=is_hit)
                        .groupby("tier")["_hit"].mean().round(3).to_dict())

    control_rate = verdicted[verdicted["sample_cohort"] == "control"]
    base = is_hit[control_rate.index].mean() if len(control_rate) else float("nan")
    lift_by_tier = {t: round(r / base, 2) if base else None for t, r in hit_rate_by_tier.items()}

    return {
        "n_scored": len(df),
        "n_verdicted": len(verdicted),                          # the coverage bound
        "hit_rate_by_tier": hit_rate_by_tier,
        "lift_by_tier": lift_by_tier,
        "signal_precision": precision,
        # TODO: signal_recall, false_positive_rate, leakage check, suggested_signal_deltas
        "suggested_signal_deltas": {},
        "notes": "TODO: top-3 retune recommendations with numbers -> FINDINGS.md",
    }


def write_feedback(summary: dict, df: pd.DataFrame, out_dir: str) -> None:
    out = Path(out_dir); (out).mkdir(parents=True, exist_ok=True)
    (out / "feedback_summary.json").write_text(json.dumps(summary, indent=2))
    fp = df[(df["sample_cohort"] == "target") & (df["verdict"] == "miss")]
    fp.to_csv(out / "false_positives.csv", index=False)
    # TODO: author FINDINGS.md (human-readable: which signals hold up, top-3 retunes).


if __name__ == "__main__":
    raise SystemExit("TODO: load(sample, oracle) -> evaluate -> write_feedback('feedback/').")
