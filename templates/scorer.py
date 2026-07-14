#!/usr/bin/env python3
"""
scorer.py — Data Scientist Agent skeleton.

Turn raw domain data into ranked, tiered candidates using a few INTERPRETABLE
signals, then emit a validation sample (targets + controls) for the QA Agent.

Fill in the four TODOs. Nothing here is domain-specific — see prompts/02_data_scientist_agent.md.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Iterable
import pandas as pd


# ── Signal archetypes (instantiate the ones your domain needs) ────────────────
def signal_peer_comparison(df: pd.DataFrame, cohort_col: str, value_col: str, k: float = 1.5):
    """Outlier within its cohort: flag rows whose value exceeds the per-cohort
    median by k * IQR. (Swap in DBSCAN if you prefer density-based clustering.)"""
    flags = pd.Series(False, index=df.index)
    for _, grp in df.groupby(cohort_col):
        q1, q3 = grp[value_col].quantile([0.25, 0.75])
        thresh = grp[value_col].median() + k * (q3 - q1)
        flags.loc[grp.index] = grp[value_col] > thresh
    return flags


def signal_global_anomaly(df: pd.DataFrame, feature_cols: list[str]):
    """Outlier vs the whole population. TODO: fit K-Means + IsolationForest here."""
    raise NotImplementedError("TODO: IsolationForest over feature_cols -> bool Series")


def signal_temporal_change(df: pd.DataFrame, now_col: str, prior_col: str, pct: float):
    """Abnormal period-over-period change beyond `pct` percent."""
    prior = df[prior_col].where(df[prior_col] > 0)
    return ((df[now_col] - prior) / prior * 100).abs() >= pct


# ── Scoring + tiering ─────────────────────────────────────────────────────────
@dataclass
class ScorerConfig:
    weights: dict[str, float] = field(default_factory=dict)   # signal -> weight (retuned via QA feedback)
    tier_names: tuple[str, ...] = ("Low", "Medium", "High", "Critical")


def score(df: pd.DataFrame, signals: dict[str, pd.Series], cfg: ScorerConfig) -> pd.DataFrame:
    out = df.copy()
    for name, flags in signals.items():
        out[f"signal_{name}"] = flags.astype(bool)
    out["num_signals"] = sum(out[f"signal_{n}"].astype(int) for n in signals)
    out["signals_fired"] = out.apply(
        lambda r: "+".join(n for n in signals if r[f"signal_{n}"]) or "none", axis=1)
    out["composite_score"] = sum(
        out[f"signal_{n}"].astype(int) * cfg.weights.get(n, 1.0) for n in signals)
    # Tier by number of signals fired (robust + explainable).
    maxn = len(signals)
    out["tier"] = out["num_signals"].apply(
        lambda n: cfg.tier_names[min(n, len(cfg.tier_names) - 1)] if maxn else cfg.tier_names[0])
    return out


def build_validation_sample(scored: pd.DataFrame, n_targets: int, n_controls: int,
                            seed: int = 42) -> pd.DataFrame:
    """Top-tier targets + stratified lower-tier controls, for the QA Agent."""
    top = scored["num_signals"].max()
    targets = scored[scored["num_signals"] == top].nlargest(n_targets, "composite_score")
    controls = (scored[scored["num_signals"] < top]
                .sample(min(n_controls, len(scored)), random_state=seed))
    return pd.concat([targets.assign(sample_cohort="target"),
                      controls.assign(sample_cohort="control")], ignore_index=True)


if __name__ == "__main__":
    raise SystemExit("TODO: load your data, assemble signals, score, write validation_sample.")
