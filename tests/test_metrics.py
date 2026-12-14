from __future__ import annotations

import pandas as pd
import pytest

from streamdash.metrics import (
    NOT_AVAILABLE,
    compute_metric,
    default_metric_format,
    format_metric,
)


@pytest.mark.parametrize(
    ("agg", "expected"),
    [
        ("sum", 220000),
        ("mean", 220000 / 6),
        ("median", 37000.0),
        ("min", 18000),
        ("max", 58000),
        ("count", 6),
        ("nunique", 6),
    ],
)
def test_aggregations(sales, agg, expected):
    assert compute_metric(sales, "Revenue", agg) == pytest.approx(expected)


def test_results_are_python_numbers(sales):
    assert type(compute_metric(sales, "Revenue", "sum")) is int
    assert type(compute_metric(sales, "Revenue", "mean")) is float
    assert type(compute_metric(sales, "Country", "nunique")) is int


def test_count_counts_non_null_cells(with_nulls):
    assert compute_metric(with_nulls, "Revenue", "count") == 3
    assert compute_metric(with_nulls, "Country", "count") == 4
    assert compute_metric(with_nulls, "Country", "nunique") == 2


@pytest.mark.parametrize(
    ("agg", "expected"),
    [
        ("sum", 0),
        ("count", 0),
        ("nunique", 0),
        ("mean", None),
        ("median", None),
        ("min", None),
        ("max", None),
    ],
)
def test_empty_data(sales, agg, expected):
    assert compute_metric(sales.iloc[0:0], "Revenue", agg) == expected


@pytest.mark.parametrize(
    ("agg", "expected"),
    [
        ("sum", None),
        ("mean", None),
        ("median", None),
        ("min", None),
        ("max", None),
        ("count", 0),
        ("nunique", 0),
    ],
)
def test_all_null_column(with_nulls, agg, expected):
    assert compute_metric(with_nulls, "Empty", agg) == expected


def test_nulls_are_skipped(with_nulls):
    assert compute_metric(with_nulls, "Revenue", "sum") == 70.0
    assert compute_metric(with_nulls, "Revenue", "mean") == pytest.approx(70 / 3)


def test_stock_regression(stock):
    column = "NEW_TARGET_RANGE_TOP_BOUNDARY"
    assert compute_metric(stock, column, "sum") == 3724
    assert compute_metric(stock, column, "median") == 514
    assert compute_metric(stock, column, "mean") == pytest.approx(532.0)


@pytest.mark.parametrize(
    ("value", "fmt", "expected"),
    [
        (220000, ",.2f", "220,000.00"),
        (220000, ",.0f", "220,000"),
        (36666.666, ",.2f", "36,666.67"),
        (0.256, ".1%", "25.6%"),
        (None, ",.2f", NOT_AVAILABLE),
        (0, ",.0f", "0"),
    ],
)
def test_format_metric(value, fmt, expected):
    assert format_metric(value, fmt) == expected


def test_default_format(sales):
    assert default_metric_format(sales, "Revenue", "sum") == ",.0f"
    assert default_metric_format(sales, "Revenue", "mean") == ",.2f"
    assert default_metric_format(sales, "Profit", "sum") == ",.2f"
    assert default_metric_format(sales, "Country", "count") == ",.0f"


def test_metrics_do_not_mutate(sales):
    before = sales.copy(deep=True)
    for agg in ["sum", "mean", "median", "min", "max", "count", "nunique"]:
        compute_metric(sales, "Revenue", agg)
    pd.testing.assert_frame_equal(sales, before)
