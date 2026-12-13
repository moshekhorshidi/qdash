"""KPI aggregation and formatting: pure Pandas, no Streamlit.

Rules for a metric over the filtered data:

* ``count`` counts non-null cells and ``nunique`` counts distinct non-null
  values; both are ``0`` for empty data.
* ``sum`` of an empty result is ``0``. A sum over rows that are all null is
  undefined (``None``), because ``min_count=1`` is used.
* ``mean``, ``median``, ``min`` and ``max`` are undefined (``None``) when there
  is no non-null value to aggregate.
* Undefined values render as ``"N/A"``, never as a misleading zero.
"""

from __future__ import annotations

import pandas as pd
from pandas.api import types as ptypes

NOT_AVAILABLE = "N/A"

Number = int | float


def compute_metric(data: pd.DataFrame, column: str, agg: str) -> Number | None:
    """Aggregate one column of ``data``. Returns a Python number or ``None``."""
    series = data[column]
    if agg == "count":
        return int(series.count())
    if agg == "nunique":
        return int(series.nunique(dropna=True))
    if series.empty:
        return 0 if agg == "sum" else None
    if agg == "sum":
        value = series.sum(min_count=1)
    elif agg in {"mean", "median", "min", "max"}:
        value = getattr(series, agg)()
    else:
        raise ValueError(f"Unsupported aggregation {agg!r}")
    if pd.isna(value):
        return None
    return value.item() if hasattr(value, "item") else value


def default_metric_format(data: pd.DataFrame, column: str, agg: str) -> str:
    """Whole numbers for counts and integer sums/extremes, two decimals otherwise."""
    if agg in {"count", "nunique"}:
        return ",.0f"
    dtype = data[column].dtype
    if agg in {"sum", "min", "max"} and ptypes.is_integer_dtype(dtype):
        return ",.0f"
    return ",.2f"


def format_metric(value: Number | None, fmt: str) -> str:
    """Format a metric value with a Python format spec; ``None`` -> ``"N/A"``."""
    if value is None:
        return NOT_AVAILABLE
    return format(value, fmt)
