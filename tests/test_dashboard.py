from __future__ import annotations

import subprocess
import sys

import pandas as pd

import streamdash as sd
from streamdash.specs import ChartSpec, FilterSpec, MetricSpec, TableSpec, humanize


def test_add_methods_chain_and_register_in_order(sales):
    dash = (
        sd.Dashboard(sales, title="Sales")
        .add_filter("Country")
        .add_filter("Year", default=[2025], label="Reporting year")
        .add_kpi("Revenue")
        .add_kpi("Profit", agg="mean", label="Avg profit", format=",.1f")
        .add_chart("bar", x="Country", y="Revenue")
        .add_chart("pie", x="Category", y="Revenue", title="Mix")
        .add_table(columns=["Country", "Revenue"])
    )
    spec = dash.spec
    assert spec.filters == (
        FilterSpec("Country", "Country", None),
        FilterSpec("Year", "Reporting year", (2025,)),
    )
    assert spec.metrics == (
        MetricSpec("Revenue", "sum", "Total Revenue", ",.0f"),
        MetricSpec("Profit", "mean", "Avg profit", ",.1f"),
    )
    assert spec.charts == (
        ChartSpec("bar", "Country", "Revenue", "sum", "Revenue by Country"),
        ChartSpec("pie", "Category", "Revenue", "sum", "Mix"),
    )
    assert spec.tables == (TableSpec(("Country", "Revenue"), "Data preview"),)


def test_caller_lists_are_copied(sales):
    default = [2025]
    columns = ["Country"]
    dash = sd.Dashboard(sales).add_filter("Year", default=default).add_table(columns=columns)
    default.append(2024)
    columns.append("Revenue")
    assert dash.spec.filters[0].default == (2025,)
    assert dash.spec.tables[0].columns == ("Country",)


def test_default_labels():
    assert humanize("Revenue") == "Revenue"
    assert humanize("order_count") == "Order count"
    assert humanize("NEW_TARGET_RANGE_TOP_BOUNDARY") == "New target range top boundary"
    assert humanize("CustomerID") == "CustomerID"


def test_default_chart_titles(sales):
    dash = sd.Dashboard(sales).add_chart("bar", x="Country", y="Profit", agg="mean")
    assert dash.spec.charts[0].title == "Average Profit by Country"


def test_registration_does_not_mutate_data(sales):
    before = sales.copy(deep=True)
    sd.Dashboard(sales).add_filter("Country").add_kpi("Revenue").add_chart(
        "line", x="Year", y="Revenue"
    ).add_table()
    pd.testing.assert_frame_equal(sales, before)


def test_spec_is_a_snapshot(sales):
    dash = sd.Dashboard(sales)
    snapshot = dash.spec
    dash.add_kpi("Revenue")
    assert snapshot.metrics == ()
    assert len(dash.spec.metrics) == 1


def test_repr(sales):
    text = repr(sd.Dashboard(sales, title="Sales").add_kpi("Revenue"))
    assert text.startswith("Dashboard(title='Sales'")
    assert "data=6x6" in text and "kpis=1" in text


def test_import_has_no_ui_side_effects():
    code = (
        "import sys, streamdash; "
        "assert 'streamlit' not in sys.modules, 'streamlit imported'; "
        "assert 'plotly' not in sys.modules, 'plotly imported'; "
        "assert streamdash.Dashboard and streamdash.ConfigurationError; "
        "print(streamdash.__version__)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == sd.__version__
    assert result.stderr == ""
