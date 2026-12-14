from __future__ import annotations

import pandas as pd
import pytest

from streamdash.filters import apply_filters, filter_options, reconcile_selection


def test_no_filters_returns_every_row(sales):
    result = apply_filters(sales, {})
    pd.testing.assert_frame_equal(result, sales)
    assert result is not sales


def test_two_filters_are_an_intersection(sales):
    result = apply_filters(sales, {"Country": ["Israel"], "Category": ["Electronics"]})
    assert result["Revenue"].tolist() == [42000]


def test_values_within_one_filter_are_or(sales):
    result = apply_filters(sales, {"Country": ["Israel", "UK"]})
    assert len(result) == 4
    assert set(result["Country"]) == {"Israel", "UK"}


def test_empty_selection_matches_nothing(sales):
    result = apply_filters(sales, {"Country": []})
    assert result.empty
    assert list(result.columns) == list(sales.columns)


def test_all_options_selected_drops_nulls_only_in_filtered_columns(with_nulls):
    options = filter_options(with_nulls, "Country")
    result = apply_filters(with_nulls, {"Country": options})
    assert len(result) == 4  # the row with a null Country is excluded
    assert result["Category"].isna().sum() == 1  # unfiltered nulls are kept
    assert result["Revenue"].isna().sum() == 2


def test_input_is_not_modified(sales):
    before = sales.copy(deep=True)
    result = apply_filters(sales, {"Country": ["USA"]})
    result.loc[:, "Revenue"] = 0
    pd.testing.assert_frame_equal(sales, before)


def test_index_is_preserved(sales):
    result = apply_filters(sales, {"Country": ["UK"]})
    assert result.index.tolist() == [2, 5]


def test_options_keep_first_appearance_order_and_skip_nulls(with_nulls):
    assert filter_options(with_nulls, "Country") == ["Israel", "UK"]
    assert filter_options(with_nulls, "Category") == ["A", "B"]


def test_options_are_python_scalars(sales):
    options = filter_options(sales, "Year")
    assert options == [2024, 2025]
    assert all(type(value) is int for value in options)


def test_datetime_options_are_timestamps():
    frame = pd.DataFrame({"Date": pd.to_datetime(["2025-01-01", "2025-02-01", "2025-01-01"])})
    options = filter_options(frame, "Date")
    assert options == [pd.Timestamp("2025-01-01"), pd.Timestamp("2025-02-01")]
    assert len(apply_filters(frame, {"Date": options[:1]})) == 2


def test_categorical_columns_filter():
    frame = pd.DataFrame(
        {"Size": pd.Categorical(["S", "M", "S", "L"], categories=["S", "M", "L", "XL"])}
    )
    assert filter_options(frame, "Size") == ["S", "M", "L"]
    assert len(apply_filters(frame, {"Size": ["S"]})) == 2


@pytest.mark.parametrize(
    ("selection", "options", "expected"),
    [
        (["UK", "France"], ["Israel", "UK"], ["UK"]),
        ([], ["Israel"], []),
        (["UK", "UK", "Israel"], ["Israel", "UK"], ["UK", "Israel"]),
        ([2025], [2024, 2025], [2025]),
    ],
)
def test_reconcile_selection(selection, options, expected):
    assert reconcile_selection(selection, options) == expected
