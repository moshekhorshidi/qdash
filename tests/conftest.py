from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


@pytest.fixture
def sales() -> pd.DataFrame:
    """The six-row example from the blueprint, plus a year and an order count."""
    return pd.DataFrame(
        {
            "Year": [2024, 2025, 2025, 2024, 2025, 2025],
            "Country": ["Israel", "USA", "UK", "Israel", "USA", "UK"],
            "Category": [
                "Electronics",
                "Electronics",
                "Clothing",
                "Clothing",
                "Furniture",
                "Furniture",
            ],
            "Revenue": [42000, 58000, 32000, 18000, 45000, 25000],
            "Profit": [6000.0, 9500.0, 4200.0, 1500.0, 7800.0, 15000.0],
            "Orders": [120, 150, 90, 60, 80, 50],
        }
    )


@pytest.fixture
def with_nulls() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Country": ["Israel", None, "UK", "Israel", "UK"],
            "Category": ["A", "B", None, "A", "B"],
            "Revenue": [10.0, 20.0, np.nan, 40.0, np.nan],
            "Empty": [np.nan] * 5,
        }
    )


@pytest.fixture
def stock() -> pd.DataFrame:
    return pd.read_csv(EXAMPLES / "data" / "stock.csv")
