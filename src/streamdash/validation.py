"""Registration-time validation.

Every check raises :class:`~streamdash.exceptions.ConfigurationError` with a
message that names the column or argument at fault. Messages never quote
record values from the data, only the analyst's own arguments.
"""

from __future__ import annotations

import datetime as dt
import numbers
from collections.abc import Hashable, Iterable, Sequence

import numpy as np
import pandas as pd
from pandas.api import types as ptypes

from streamdash.exceptions import ConfigurationError
from streamdash.filters import filter_options
from streamdash.specs import (
    AGGREGATIONS,
    CHART_KINDS,
    COUNTING_AGGREGATIONS,
    MAX_FILTER_OPTIONS,
    NUMERIC_AGGREGATIONS,
)


def validate_data(data: object) -> pd.DataFrame:
    """The dashboard's data must be a DataFrame with unique string column names."""
    if not isinstance(data, pd.DataFrame):
        raise ConfigurationError(
            f"Dashboard data must be a pandas DataFrame, got {type(data).__name__}."
        )
    if isinstance(data.columns, pd.MultiIndex):
        raise ConfigurationError(
            "Dashboard data must have flat column names; flatten the MultiIndex columns first."
        )
    bad = [repr(c) for c in data.columns if not isinstance(c, str)]
    if bad:
        raise ConfigurationError(
            "Every column name must be a string; rename these columns: " + ", ".join(bad[:5])
        )
    duplicated = sorted(set(data.columns[data.columns.duplicated()]))
    if duplicated:
        raise ConfigurationError(
            "Column names must be unique; duplicated: " + ", ".join(duplicated)
        )
    return data


def validate_text(value: object, argument: str) -> str:
    """A required, non-blank string argument such as ``title`` or ``key``."""
    if not isinstance(value, str) or not value.strip():
        raise ConfigurationError(f"{argument} must be a non-empty string.")
    return value


def validate_optional_text(value: object, argument: str) -> str | None:
    if value is None:
        return None
    return validate_text(value, argument)


def validate_column(data: pd.DataFrame, column: object, argument: str = "column") -> str:
    """``column`` must name an existing column of ``data``."""
    if not isinstance(column, str):
        raise ConfigurationError(f"{argument} must be a column name string, got {column!r}.")
    if column not in data.columns:
        available = ", ".join(map(repr, list(data.columns)[:20]))
        more = "" if len(data.columns) <= 20 else ", …"
        raise ConfigurationError(
            f"{argument}={column!r} is not a column of the data. Available columns: "
            f"{available}{more}."
        )
    return column


def validate_aggregation(agg: object) -> str:
    if agg not in AGGREGATIONS:
        raise ConfigurationError(
            f"agg={agg!r} is not supported. Use one of: {', '.join(AGGREGATIONS)}."
        )
    return str(agg)


def is_numeric_column(series: pd.Series) -> bool:
    """Numeric and not boolean."""
    return ptypes.is_numeric_dtype(series.dtype) and not ptypes.is_bool_dtype(series.dtype)


def validate_aggregatable(data: pd.DataFrame, column: str, agg: str, argument: str) -> None:
    """Numeric aggregations need a numeric column; counts accept any scalar column."""
    if agg in COUNTING_AGGREGATIONS:
        return
    if agg in NUMERIC_AGGREGATIONS and not is_numeric_column(data[column]):
        raise ConfigurationError(
            f"agg={agg!r} needs a numeric column, but {argument}={column!r} has dtype "
            f"{data[column].dtype}. Convert it with pd.to_numeric, or use agg='count' "
            "or agg='nunique'."
        )


def validate_format(fmt: object) -> str:
    """``fmt`` must be a Python format spec that accepts both ints and floats."""
    if not isinstance(fmt, str):
        raise ConfigurationError(f"format must be a string such as ',.2f', got {fmt!r}.")
    try:
        format(1234.5, fmt)
        format(7, fmt)
    except (ValueError, TypeError) as error:
        raise ConfigurationError(
            f"format={fmt!r} is not a valid numeric format spec (for example ',.2f', "
            "',.0f' or '.1%')."
        ) from error
    return fmt


def _scalar_family(value: object) -> str | None:
    """Group a cell value into a comparable family, or ``None`` if unsupported."""
    if isinstance(value, (bool, np.bool_)):
        return "boolean"
    if isinstance(value, str):
        return "text"
    if isinstance(value, (pd.Timestamp, dt.datetime, dt.date)):
        return "datetime"
    if isinstance(value, (pd.Timedelta, dt.timedelta)):
        return "timedelta"
    if isinstance(value, numbers.Number) and not isinstance(value, complex):
        return "number"
    return None


def validate_filter_column(data: pd.DataFrame, column: str) -> list[Hashable]:
    """Check a column can back a categorical filter and return its options."""
    series = data[column]
    if not (
        ptypes.is_object_dtype(series.dtype)
        or ptypes.is_string_dtype(series.dtype)
        or isinstance(series.dtype, pd.CategoricalDtype)
        or ptypes.is_numeric_dtype(series.dtype)
        or ptypes.is_datetime64_any_dtype(series.dtype)
        or ptypes.is_timedelta64_dtype(series.dtype)
    ):
        raise ConfigurationError(
            f"Column {column!r} has dtype {series.dtype}, which cannot be used as a filter."
        )

    non_null = series.dropna()
    if ptypes.is_object_dtype(series.dtype) or isinstance(series.dtype, pd.CategoricalDtype):
        families = set()
        for value in _distinct(non_null):
            family = _scalar_family(value)
            if family is None:
                raise ConfigurationError(
                    f"Column {column!r} contains {type(value).__name__} values; filters only "
                    "support scalar values such as text, numbers, booleans and dates."
                )
            families.add(family)
        if len(families) > 1:
            raise ConfigurationError(
                f"Column {column!r} mixes {' and '.join(sorted(families))} values; convert it "
                "to one type (for example with .astype(str)) before filtering on it."
            )

    count = int(non_null.nunique())
    if count > MAX_FILTER_OPTIONS:
        raise ConfigurationError(
            f"Column {column!r} has {count:,} distinct values; filters support at most "
            f"{MAX_FILTER_OPTIONS:,}. Bucket the column or leave it unfiltered."
        )
    return filter_options(data, column)


def _distinct(series: pd.Series) -> pd.Series:
    """Distinct values, or every value when some are unhashable (lists, dicts)."""
    try:
        return series.drop_duplicates()
    except TypeError:
        return series


def validate_filter_default(
    default: object, options: Sequence[Hashable], column: str
) -> tuple[Hashable, ...] | None:
    """``default`` is ``None`` (select all) or a list of existing options."""
    if default is None:
        return None
    if isinstance(default, (str, bytes)) or not isinstance(default, Iterable):
        raise ConfigurationError(
            f"default for filter {column!r} must be a list of values, for example "
            f"default=[{default!r}]."
        )
    values: list[Hashable] = []
    for value in default:
        if value not in values:
            values.append(value)
    missing = [value for value in values if value not in options]
    if missing:
        shown = ", ".join(map(repr, missing[:5]))
        raise ConfigurationError(
            f"default for filter {column!r} has {len(missing)} value(s) that never occur in "
            f"the column: {shown}. Check spelling and type (2025 is not '2025')."
        )
    return tuple(values)


def validate_chart(data: pd.DataFrame, kind: object, x: object, y: object, agg: object) -> None:
    if kind not in CHART_KINDS:
        raise ConfigurationError(
            f"kind={kind!r} is not a supported chart. Use one of: {', '.join(CHART_KINDS)}."
        )
    x = validate_column(data, x, "x")
    y = validate_column(data, y, "y")
    agg = validate_aggregation(agg)
    validate_aggregatable(data, y, agg, "y")
    if kind == "line":
        dtype = data[x].dtype
        if not (is_numeric_column(data[x]) or ptypes.is_datetime64_any_dtype(dtype)):
            raise ConfigurationError(
                f"Line charts need a numeric or datetime x, but x={x!r} has dtype {dtype}. "
                "Parse dates before registering, e.g. pd.read_csv(..., parse_dates=[...])."
            )


def validate_table_columns(data: pd.DataFrame, columns: object) -> tuple[str, ...] | None:
    if columns is None:
        return None
    if isinstance(columns, (str, bytes)) or not isinstance(columns, Iterable):
        raise ConfigurationError(
            f"columns must be a list of column names, for example columns=[{columns!r}]."
        )
    names = tuple(columns)
    if not names:
        raise ConfigurationError("columns must name at least one column, or be None for all.")
    for name in names:
        validate_column(data, name, "columns")
    duplicated = sorted({name for name in names if names.count(name) > 1})
    if duplicated:
        raise ConfigurationError("columns lists a column twice: " + ", ".join(duplicated))
    return names
