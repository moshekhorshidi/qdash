"""Streamlit rendering: widgets, keys, reset, layout and status messages.

This is the only module that imports Streamlit. It relies on Streamlit's own
rerun model: every widget interaction reruns the analyst's script, the
dashboard is rebuilt, and filter selections survive through session state
under stable keys.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterator, Mapping, Sequence
from typing import Any, TypeVar

import pandas as pd
import streamlit as st

from streamdash.charts import build_figure
from streamdash.exceptions import ChartDataError
from streamdash.filters import apply_filters, filter_options, reconcile_selection
from streamdash.metrics import compute_metric, format_metric
from streamdash.specs import ChartSpec, DashboardSpec, FilterSpec, MetricSpec, TableSpec

T = TypeVar("T")

METRICS_PER_ROW = 3
CHARTS_PER_ROW = 2
EMPTY_MESSAGE = "No records match the current filters. Change or reset the filters in the sidebar."


def filter_key(dashboard_key: str, column: str) -> str:
    return f"streamdash:{dashboard_key}:filter:{column}"


def reset_key(dashboard_key: str) -> str:
    return f"streamdash:{dashboard_key}:reset"


def chart_key(dashboard_key: str, index: int) -> str:
    return f"streamdash:{dashboard_key}:chart:{index}"


def table_key(dashboard_key: str, index: int) -> str:
    return f"streamdash:{dashboard_key}:table:{index}"


def rows(items: Sequence[T], size: int) -> Iterator[Sequence[T]]:
    """Split ``items`` into consecutive rows of at most ``size``."""
    for start in range(0, len(items), size):
        yield items[start : start + size]


def format_option(value: Any) -> str:
    """Show midnight timestamps as plain dates in filter widgets."""
    if isinstance(value, pd.Timestamp) and value == value.normalize():
        return value.date().isoformat()
    return str(value)


def render(data: pd.DataFrame, spec: DashboardSpec) -> None:
    """Render one complete dashboard into the current Streamlit run."""
    st.set_page_config(page_title=spec.title, layout="wide")
    st.title(spec.title)

    selections = render_filters(data, spec.filters, spec.key)
    filtered = apply_filters(data, selections)
    if filtered.empty:
        st.info(EMPTY_MESSAGE)

    render_metrics(filtered, spec.metrics)
    if not filtered.empty:
        render_charts(filtered, spec.charts, spec.key)
    render_tables(filtered, spec.tables, spec.key)


def _restore_defaults(defaults: Mapping[str, list[Hashable]]) -> None:
    """Reset callback: runs before the next rerun, so widgets pick up the values."""
    for key, values in defaults.items():
        st.session_state[key] = list(values)


def render_filters(
    data: pd.DataFrame, filters: Sequence[FilterSpec], dashboard_key: str
) -> dict[str, list[Hashable]]:
    if not filters:
        return {}

    st.sidebar.header("Filters")
    defaults: dict[str, list[Hashable]] = {}
    selections: dict[str, list[Hashable]] = {}
    for spec in filters:
        options = filter_options(data, spec.column)
        default = list(options) if spec.default is None else list(spec.default)
        default = reconcile_selection(default, options)
        key = filter_key(dashboard_key, spec.column)
        defaults[key] = default

        # Seed or reconcile the widget's state *before* the widget is created;
        # never pass `default=` as well, which Streamlit warns about.
        if key in st.session_state:
            st.session_state[key] = reconcile_selection(st.session_state[key], options)
        else:
            st.session_state[key] = default

        selected = st.sidebar.multiselect(
            spec.label, options=options, key=key, format_func=format_option
        )
        selections[spec.column] = list(selected)

    st.sidebar.button(
        "Reset filters",
        key=reset_key(dashboard_key),
        on_click=_restore_defaults,
        args=(defaults,),
        help="Restore every filter to its configured default.",
    )
    return selections


def render_metrics(filtered: pd.DataFrame, metrics: Sequence[MetricSpec]) -> None:
    for row in rows(metrics, METRICS_PER_ROW):
        for column, spec in zip(st.columns(len(row)), row, strict=True):
            value = compute_metric(filtered, spec.column, spec.agg)
            column.metric(spec.label, format_metric(value, spec.format))


def render_charts(filtered: pd.DataFrame, charts: Sequence[ChartSpec], dashboard_key: str) -> None:
    index = 0
    for row in rows(charts, CHARTS_PER_ROW):
        for column, spec in zip(st.columns(len(row)), row, strict=True):
            with column:
                try:
                    figure = build_figure(filtered, spec)
                except ChartDataError as error:
                    st.warning(str(error))
                else:
                    if figure is None:
                        st.caption(f"{spec.title}: nothing to plot for the current filters.")
                    else:
                        st.plotly_chart(figure, key=chart_key(dashboard_key, index))
            index += 1


def render_tables(filtered: pd.DataFrame, tables: Sequence[TableSpec], dashboard_key: str) -> None:
    for index, spec in enumerate(tables):
        frame = filtered if spec.columns is None else filtered.loc[:, list(spec.columns)]
        st.subheader(spec.title)
        st.caption(f"{len(frame):,} rows")
        st.dataframe(frame, hide_index=True, key=table_key(dashboard_key, index))
