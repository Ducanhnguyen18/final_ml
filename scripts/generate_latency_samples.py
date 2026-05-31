"""Generate two latency datasets for MDD analysis (Flask-like vs FastAPI-like)."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=Path("data/mdd"))
    parser.add_argument("--n", type=int, default=1000)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    # v1: slower backend (simulated Flask stack)
    latency_v1 = RNG.normal(loc=0.180, scale=0.035, size=args.n).clip(min=0.02)
    # v2: faster backend (simulated FastAPI + uvicorn)
    latency_v2 = RNG.normal(loc=0.095, scale=0.020, size=args.n).clip(min=0.01)

    pd.DataFrame({"latency_sec": latency_v1}).to_csv(
        args.out_dir / "latency_v1_flask.csv", index=False
    )
    pd.DataFrame({"latency_sec": latency_v2}).to_csv(
        args.out_dir / "latency_v2_fastapi.csv", index=False
    )
    print(f"Wrote {args.n} samples per file to {args.out_dir}")


if __name__ == "__main__":
    main()
