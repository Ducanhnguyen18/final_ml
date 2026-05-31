"""Generate synthetic daily demand dataset (SKU-level sales)."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
SKUS = [f"SKU-{i:03d}" for i in range(1, 51)]
START = pd.Timestamp("2023-01-01")
DAYS = 730


def generate_sales(n_skus: int = 50, days: int = DAYS, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    skus = [f"SKU-{i:03d}" for i in range(1, n_skus + 1)]
    dates = pd.date_range(START, periods=days, freq="D")
    rows = []

    for sku_idx, sku in enumerate(skus):
        base = 20 + (sku_idx % 10) * 5
        trend = np.linspace(0, 10, days)
        season = 8 * np.sin(2 * np.pi * np.arange(days) / 7)
        promo = (rng.random(days) < 0.08).astype(int)
        noise = rng.normal(0, 3, days)
        qty = np.maximum(0, base + trend + season + promo * 15 + noise).round().astype(int)

        for d, q, p in zip(dates, qty, promo):
            rows.append(
                {
                    "date": d.date().isoformat(),
                    "sku": sku,
                    "quantity": int(q),
                    "promo": int(p),
                    "category_id": sku_idx % 5,
                }
            )

    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data/raw/sales.csv"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    df = generate_sales(seed=args.seed)
    df.to_csv(args.output, index=False)
    print(f"Wrote {len(df)} rows to {args.output}")


if __name__ == "__main__":
    main()
