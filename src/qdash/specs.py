"""Component specifications: the frozen data contracts behind the public API.

``Dashboard.add_*`` methods validate their arguments and store one of these
immutable records. The renderer reads them; nothing mutates them.
"""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass
from typing import Literal

Aggregation = Literal["sum", "mean", "median", "min", "max", "count", "nunique"]
ChartKind = Literal["bar", "line", "pie"]

#: Every supported aggregation, in documentation order.
AGGREGATIONS: tuple[str, ...] = ("sum", "mean", "median", "min", "max", "count", "nunique")
#: Aggregations that need a numeric column.
NUMERIC_AGGREGATIONS: frozenset[str] = frozenset({"sum", "mean", "median", "min", "max"})
#: Aggregations that accept any supported scalar column.
COUNTING_AGGREGATIONS: frozenset[str] = frozenset({"count", "nunique"})
#: Supported chart kinds.
CHART_KINDS: tuple[str, ...] = ("bar", "line", "pie")
#: Filters with more distinct non-null values than this are rejected in v0.1.
MAX_FILTER_OPTIONS = 1000

_AGG_WORDS = {
    "sum": "Total",
    "mean": "Average",
    "median": "Median",
    "min": "Minimum",
    "max": "Maximum",
    "count": "Count of",
    "nunique": "Distinct",
}


@dataclass(frozen=True)
class FilterSpec:
    """A sidebar multiselect over one categorical column.

    ``default`` is ``None`` to select every option, or the explicit tuple of
    values selected on first load and after a reset.
    """

    column: str
    label: str
    default: tuple[Hashable, ...] | None = None


@dataclass(frozen=True)
class MetricSpec:
    """A KPI card: one aggregation of one column of the filtered data."""

    column: str
    agg: str
    label: str
    format: str


@dataclass(frozen=True)
class ChartSpec:
    """A Plotly chart of ``agg(y)`` grouped by ``x`` over the filtered data."""

    kind: str
    x: str
    y: str
    agg: str
    title: str


@dataclass(frozen=True)
class TableSpec:
    """An interactive preview of the filtered records."""

    columns: tuple[str, ...] | None
    title: str


@dataclass(frozen=True)
class DashboardSpec:
    """Everything the renderer needs, apart from the data itself."""

    title: str
    key: str
    filters: tuple[FilterSpec, ...] = ()
    metrics: tuple[MetricSpec, ...] = ()
    charts: tuple[ChartSpec, ...] = ()
    tables: tuple[TableSpec, ...] = ()


def humanize(column: str) -> str:
    """Turn a column name into a readable label.

    ``"order_count"`` becomes ``"Order count"`` and ``"NEW_TARGET"`` becomes
    ``"New target"``; names that already contain capitals and no underscores
    (``"Revenue"``, ``"CustomerID"``) are kept as written.
    """
    text = " ".join(column.replace("_", " ").split())
    if not text:
        return column
    if "_" in column or text.isupper() or text.islower():
        return text[0].upper() + text[1:].lower()
    return text


def default_metric_label(column: str, agg: str) -> str:
    """``"Total Revenue"``, ``"Average Profit"``, ``"Count of Orders"``…"""
    return f"{_AGG_WORDS[agg]} {humanize(column)}"


def default_chart_title(x: str, y: str, agg: str) -> str:
    """``"Revenue by Country"``; non-sum aggregations name themselves."""
    measure = humanize(y) if agg == "sum" else default_metric_label(y, agg)
    return f"{measure} by {humanize(x)}"
