#!/usr/bin/env python3
"""Compare the deterministic customer-churn QA output with its reviewed baseline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = ROOT / "examples/customer-churn/output/feedback/feedback_summary.json"
DEFAULT_BASELINE = ROOT / "evaluation/customer-churn-baseline.json"


def compare(report: dict[str, Any], baseline: dict[str, Any]) -> dict[str, Any]:
    tolerance = float(baseline["comparison_tolerance"])
    failures = []
    for name, expected in baseline["expected_counts"].items():
        actual = report.get(name)
        if actual != expected:
            failures.append(
                {"field": name, "expected": expected, "actual": actual, "reason": "count mismatch"}
            )

    for section in ("hit_rate_by_tier", "signal_precision"):
        expected_values = baseline[section]
        actual_values = report.get(section, {})
        for name, expected in expected_values.items():
            actual = actual_values.get(name)
            if not isinstance(actual, (int, float)):
                failures.append(
                    {"field": f"{section}.{name}", "expected": expected, "actual": actual, "reason": "missing metric"}
                )
            elif abs(float(actual) - float(expected)) > tolerance:
                failures.append(
                    {
                        "field": f"{section}.{name}",
                        "expected": expected,
                        "actual": actual,
                        "tolerance": tolerance,
                        "reason": "metric drift",
                    }
                )

    red_herring = baseline["red_herring_signal"]
    signal_precision = report.get("signal_precision", {})
    red_herring_value = signal_precision.get(red_herring)
    other_values = [
        value for name, value in signal_precision.items()
        if name != red_herring and isinstance(value, (int, float))
    ]
    if not isinstance(red_herring_value, (int, float)) or not other_values:
        failures.append(
            {
                "field": red_herring,
                "actual": red_herring_value,
                "reason": "red-herring comparison could not be evaluated",
            }
        )
    elif red_herring_value >= max(other_values):
        failures.append(
            {
                "field": red_herring,
                "actual": red_herring_value,
                "strongest_other_signal": max(other_values),
                "reason": "the planted red-herring signal is no longer weaker than the other signals",
            }
        )

    return {
        "status": "failed" if failures else "passed",
        "baseline": baseline.get("baseline_name"),
        "tolerance": tolerance,
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check deterministic three-agent model/QA regression.")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        result = compare(report, baseline)
    except Exception as exc:
        print(json.dumps({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 1 if result["status"] != "passed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
