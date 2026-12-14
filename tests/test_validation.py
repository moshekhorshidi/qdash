from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import streamdash as sd
from streamdash import ConfigurationError


@pytest.fixture
def dash(sales):
    return sd.Dashboard(sales, title="Sales")


def test_configuration_error_is_a_value_error():
    assert issubclass(ConfigurationError, ValueError)
    assert issubclass(ConfigurationError, sd.StreamDashError)


@pytest.mark.parametrize("data", [None, [1, 2], {"a": [1]}, pd.Series([1])])
def test_data_must_be_a_dataframe(data):
    with pytest.raises(ConfigurationError, match="pandas DataFrame"):
        sd.Dashboard(data)


def test_column_names_must_be_strings():
    with pytest.raises(ConfigurationError, match="string"):
        sd.Dashboard(pd.DataFrame({0: [1], "b": [2]}))


def test_column_names_must_be_unique():
    frame = pd.DataFrame([[1, 2]], columns=["a", "a"])
    with pytest.raises(ConfigurationError, match="unique"):
        sd.Dashboard(frame)


def test_multiindex_columns_are_rejected():
    frame = pd.DataFrame([[1, 2]], columns=pd.MultiIndex.from_tuples([("a", "x"), ("a", "y")]))
    with pytest.raises(ConfigurationError, match="MultiIndex"):
        sd.Dashboard(frame)


@pytest.mark.parametrize(("argument", "value"), [("title", ""), ("title", "  "), ("key", "")])
def test_title_and_key_must_be_non_empty(sales, argument, value):
    with pytest.raises(ConfigurationError, match=argument):
        sd.Dashboard(sales, **{argument: value})


def test_unknown_column_lists_available_columns(dash):
    with pytest.raises(ConfigurationError, match=r"'Revnue' is not a column.*'Revenue'"):
        dash.add_kpi("Revnue")


def test_unknown_aggregation(dash):
    with pytest.raises(ConfigurationError, match="agg='total'"):
        dash.add_kpi("Revenue", agg="total")


def test_numeric_aggregation_on_text_column(dash):
    with pytest.raises(ConfigurationError, match="numeric column"):
        dash.add_kpi("Country", agg="sum")
    dash.add_kpi("Country", agg="nunique")  # counting works on any scalar column


def test_boolean_columns_are_not_numeric_for_sums():
    frame = pd.DataFrame({"flag": [True, False]})
    with pytest.raises(ConfigurationError, match="numeric column"):
        sd.Dashboard(frame).add_kpi("flag", agg="sum")


@pytest.mark.parametrize("fmt", ["d", ",.2q", 12])
def test_invalid_format(dash, fmt):
    with pytest.raises(ConfigurationError, match="format"):
        dash.add_kpi("Revenue", format=fmt)


def test_unknown_chart_kind(dash):
    with pytest.raises(ConfigurationError, match="kind='scatter'"):
        dash.add_chart("scatter", x="Country", y="Revenue")


def test_chart_columns_are_checked(dash):
    with pytest.raises(ConfigurationError, match="x='Nation'"):
        dash.add_chart("bar", x="Nation", y="Revenue")
    with pytest.raises(ConfigurationError, match="y='Sales'"):
        dash.add_chart("bar", x="Country", y="Sales")


def test_chart_y_must_be_numeric_unless_counting(dash):
    with pytest.raises(ConfigurationError, match="numeric column"):
        dash.add_chart("bar", x="Country", y="Category")
    dash.add_chart("bar", x="Country", y="Category", agg="nunique")


def test_line_chart_needs_numeric_or_datetime_x(dash):
    with pytest.raises(ConfigurationError, match="Line charts"):
        dash.add_chart("line", x="Country", y="Revenue")
    dash.add_chart("line", x="Year", y="Revenue")


def test_duplicate_filter(dash):
    dash.add_filter("Country")
    with pytest.raises(ConfigurationError, match="already registered"):
        dash.add_filter("Country")


def test_filter_default_must_be_a_list(dash):
    with pytest.raises(ConfigurationError, match=r"default=\['Israel'\]"):
        dash.add_filter("Country", default="Israel")


def test_filter_default_values_must_exist(dash):
    with pytest.raises(ConfigurationError, match="never occur"):
        dash.add_filter("Year", default=["2025"])


def test_filter_rejects_container_values():
    frame = pd.DataFrame({"tags": [["a"], ["b"]]})
    with pytest.raises(ConfigurationError, match="scalar"):
        sd.Dashboard(frame).add_filter("tags")


def test_filter_rejects_mixed_types():
    frame = pd.DataFrame({"code": ["A1", 2, "B3"]})
    with pytest.raises(ConfigurationError, match="mixes"):
        sd.Dashboard(frame).add_filter("code")


def test_filter_accepts_ints_and_floats_together():
    frame = pd.DataFrame({"n": pd.Series([1, 2.5, 3], dtype=object)})
    sd.Dashboard(frame).add_filter("n")


def test_filter_rejects_high_cardinality():
    frame = pd.DataFrame({"id": np.arange(1001)})
    with pytest.raises(ConfigurationError, match="1,001 distinct"):
        sd.Dashboard(frame).add_filter("id")
    sd.Dashboard(frame.head(1000)).add_filter("id")


def test_table_columns(dash):
    with pytest.raises(ConfigurationError, match="columns='Nation'"):
        dash.add_table(columns=["Nation"])
    with pytest.raises(ConfigurationError, match="list of column names"):
        dash.add_table(columns="Country")
    with pytest.raises(ConfigurationError, match="at least one"):
        dash.add_table(columns=[])
    with pytest.raises(ConfigurationError, match="twice"):
        dash.add_table(columns=["Country", "Country"])


def test_errors_do_not_quote_record_values():
    frame = pd.DataFrame({"secret": ["s3cr3t-value", 5]})
    with pytest.raises(ConfigurationError) as info:
        sd.Dashboard(frame).add_filter("secret")
    assert "s3cr3t-value" not in str(info.value)
