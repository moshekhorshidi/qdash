"""Regenerate the synthetic sales dataset used by the examples and the site demo.

Run with any Python 3.10+ (standard library only):

    python scripts/make_sample_data.py

The numbers are invented and deterministic (fixed seed). They describe no
real company.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "examples" / "data" / "sales.csv"

COUNTRIES = {"Israel": 0.8, "USA": 1.6, "UK": 1.0, "Germany": 1.2}
CATEGORIES = {
    # name: (base revenue per month, margin, average order value)
    "Electronics": (21000, 0.11, 420),
    "Clothing": (9000, 0.18, 85),
    "Furniture": (14000, 0.07, 610),
}
SEASON = [0.86, 0.82, 0.95, 0.97, 1.0, 0.98, 0.96, 0.99, 1.02, 1.05, 1.22, 1.38]


def main() -> None:
    rng = random.Random(2025)
    rows = []
    for year in (2024, 2025):
        growth = 1.0 if year == 2024 else 1.09
        for month in range(1, 13):
            for country, size in COUNTRIES.items():
                for category, (base, margin, ticket) in CATEGORIES.items():
                    revenue = base * size * growth * SEASON[month - 1] * rng.uniform(0.85, 1.15)
                    profit = revenue * (margin + rng.uniform(-0.09, 0.06))
                    orders = max(1, round(revenue / (ticket * rng.uniform(0.9, 1.1))))
                    rows.append(
                        {
                            "Date": f"{year}-{month:02d}-01",
                            "Year": year,
                            "Country": country,
                            "Category": category,
                            "Revenue": round(revenue),
                            "Profit": round(profit),
                            "Orders": orders,
                        }
                    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
