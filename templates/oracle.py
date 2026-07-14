#!/usr/bin/env python3
"""
oracle.py — Product Manager Agent skeleton (the ground-truth oracle).

For each candidate, return an INDEPENDENT verdict from an authoritative external
source. Never fabricate: no answer -> verdict="unknown".

Fill in the two TODOs. See prompts/01_product_manager_agent.md.
"""
from __future__ import annotations
import os
from dataclasses import dataclass
from typing import Any
import pandas as pd


@dataclass
class OracleVerdict:
    id: str
    truth_value: Any = None
    confidence: float = 0.0
    verdict: str = "unknown"        # "hit" | "miss" | "unknown"
    viable: bool = False
    review_needed: bool = False
    notes: str = ""


def fetch_truth(candidate: dict) -> Any:
    """TODO: call your authoritative source (API/DB/file). Read secrets from env:
        api_key = os.environ["YOUR_SOURCE_API_KEY"]
    Return the raw truth for this candidate, or None if the source has no answer."""
    raise NotImplementedError


def is_viable(truth_value: Any) -> bool:
    """TODO: the domain viability rule — given the truth, is this a genuine, actionable hit?"""
    raise NotImplementedError


def evaluate_one(candidate: dict) -> OracleVerdict:
    truth = fetch_truth(candidate)
    if truth is None:
        return OracleVerdict(id=candidate["id"], verdict="unknown", notes="no source answer")
    return OracleVerdict(
        id=candidate["id"],
        truth_value=truth,
        confidence=1.0,
        verdict="hit" if is_viable(truth) else "miss",
        viable=is_viable(truth),
    )


def evaluate(input_path: str, output_path: str) -> None:
    """Batchable entry point: read candidates, write oracle_output rows."""
    df = pd.read_csv(input_path)
    rows = [evaluate_one(r._asdict() if hasattr(r, "_asdict") else dict(r))
            for _, r in df.iterrows()]
    pd.DataFrame([v.__dict__ for v in rows]).to_csv(output_path, index=False)


if __name__ == "__main__":
    raise SystemExit("TODO: evaluate(input_path, output_path) on a 10-row smoke test first.")
