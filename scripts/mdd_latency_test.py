"""MDD statistical test: compare two API latency distributions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from scipy import stats


def run_test(path_a: Path, path_b: Path, alpha: float = 0.05) -> dict:
    a = pd.read_csv(path_a)["latency_sec"]
    b = pd.read_csv(path_b)["latency_sec"]

    # H0: equal means; H1: means differ (Welch t-test, unequal variance)
    t_stat, p_value = stats.ttest_ind(a, b, equal_var=False)

    result = {
        "h0": "mean(latency_v1) == mean(latency_v2)",
        "h1": "mean(latency_v1) != mean(latency_v2)",
        "test": "Welch independent t-test",
        "alpha": alpha,
        "n_v1": int(len(a)),
        "n_v2": int(len(b)),
        "mean_v1_sec": round(float(a.mean()), 4),
        "mean_v2_sec": round(float(b.mean()), 4),
        "std_v1_sec": round(float(a.std()), 4),
        "std_v2_sec": round(float(b.std()), 4),
        "t_statistic": round(float(t_stat), 4),
        "p_value": round(float(p_value), 6),
        "reject_h0": bool(p_value < alpha),
        "conclusion": (
            "Reject H0: latencies differ significantly."
            if p_value < alpha
            else "Fail to reject H0: no significant difference."
        ),
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--v1", type=Path, default=Path("data/mdd/latency_v1_flask.csv")
    )
    parser.add_argument(
        "--v2", type=Path, default=Path("data/mdd/latency_v2_fastapi.csv")
    )
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument(
        "--output", type=Path, default=Path("data/mdd/test_result.json")
    )
    args = parser.parse_args()

    result = run_test(args.v1, args.v2, args.alpha)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
