from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from streamdash.charts import aggregate_chart, build_figure, value_column
from streamdash.exceptions import ChartDataError
from streamdash.specs import ChartSpec


def spec(kind="bar", x="Country", y="Revenue", agg="sum", title="Chart") -> ChartSpec:
    return ChartSpec(kind=kind, x=x, y=y, agg=agg, title=title)


def test_duplicate_categories_become_one_point_per_group(sales):
    result = aggregate_chart(sales, "Country", "Revenue", "sum", "bar")
    assert result.to_dict("list") == {
        "Country": ["Israel", "USA", "UK"],
        "Revenue": [60000, 103000, 57000],
    }


@pytest.mark.parametrize(
    ("agg", "expected"),
    [
        ("mean", [30000, 51500, 28500]),
        ("min", [18000, 45000, 25000]),
        ("max", [42000, 58000, 32000]),
        ("count", [2, 2, 2]),
        ("nunique", [2, 2, 2]),
    ],
)
def test_aggregations(sales, agg, expected):
    result = aggregate_chart(sales, "Country", "Revenue", agg, "bar")
    assert result["Revenue"].tolist() == expected


def test_line_charts_are_sorted_by_x():
    frame = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2025-03-01", "2025-01-01", "2025-02-01", "2025-01-01"]),
            "Revenue": [3, 1, 2, 10],
        }
    )
    result = aggregate_chart(frame, "Date", "Revenue", "sum", "line")
    assert result["Revenue"].tolist() == [11, 2, 3]
    assert result["Date"].is_monotonic_increasing


def test_bars_keep_first_appearance_order():
    frame = pd.DataFrame({"x": ["b", "a", "b"], "y": [1, 2, 3]})
    assert aggregate_chart(frame, "x", "y", "sum", "bar")["x"].tolist() == ["b", "a"]


def test_null_groups_and_undefined_values_are_dropped(with_nulls):
    result = aggregate_chart(with_nulls, "Country", "Revenue", "mean", "bar")
    assert result.to_dict("list") == {"Country": ["Israel"], "Revenue": [25.0]}


def test_frequency_chart_of_a_column_by_itself(sales):
    name = value_column("Country", "Country", "count")
    result = aggregate_chart(sales, "Country", "Country", "count", "bar")
    assert name == "Country (count)"
    assert result[name].tolist() == [2, 2, 2]


def test_categorical_x_only_shows_observed_groups():
    frame = pd.DataFrame({"x": pd.Categorical(["a", "a"], categories=["a", "b"]), "y": [1, 2]})
    assert aggregate_chart(frame, "x", "y", "sum", "bar")["x"].tolist() == ["a"]


def test_bar_figure_data(sales):
    figure = build_figure(sales, spec(title="Revenue by country"))
    trace = figure.data[0]
    assert trace.type == "bar"
    assert list(trace.x) == ["Israel", "USA", "UK"]
    assert list(trace.y) == [60000, 103000, 57000]
    assert figure.layout.title.text == "Revenue by country"


def test_pie_figure_data(sales):
    figure = build_figure(sales, spec(kind="pie", x="Category"))
    trace = figure.data[0]
    assert trace.type == "pie"
    assert list(trace.labels) == ["Electronics", "Clothing", "Furniture"]
    assert list(trace.values) == [100000, 50000, 70000]


def test_line_figure_data():
    frame = pd.DataFrame({"Year": [2025, 2024, 2025], "Revenue": [1, 2, 3]})
    figure = build_figure(frame, spec(kind="line", x="Year"))
    assert list(figure.data[0].x) == [2024, 2025]
    assert list(figure.data[0].y) == [2, 4]


def test_pie_with_negative_values_raises_chart_data_error():
    frame = pd.DataFrame({"Category": ["a", "b"], "Profit": [5, -3]})
    with pytest.raises(ChartDataError, match="negative"):
        build_figure(frame, spec(kind="pie", x="Category", y="Profit"))


def test_pie_with_zero_total_raises_chart_data_error():
    frame = pd.DataFrame({"Category": ["a", "b"], "Profit": [0, 0]})
    with pytest.raises(ChartDataError, match="positive total"):
        build_figure(frame, spec(kind="pie", x="Category", y="Profit"))


def test_empty_data_gives_no_figure(sales):
    assert build_figure(sales.iloc[0:0], spec()) is None
    assert build_figure(sales.iloc[0:0], spec(kind="pie", x="Category")) is None


def test_all_null_y_gives_no_figure():
    frame = pd.DataFrame({"x": ["a", "b"], "y": [np.nan, np.nan]})
    assert build_figure(frame, spec(x="x", y="y")) is None
