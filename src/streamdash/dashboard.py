"""The public facade: declare a dashboard, then render it with ``run()``."""

from __future__ import annotations

from collections.abc import Hashable, Sequence

import pandas as pd

from streamdash.exceptions import ConfigurationError
from streamdash.metrics import default_metric_format
from streamdash.specs import (
    ChartSpec,
    DashboardSpec,
    FilterSpec,
    MetricSpec,
    TableSpec,
    default_chart_title,
    default_metric_label,
    humanize,
)
from streamdash.validation import (
    validate_aggregatable,
    validate_aggregation,
    validate_chart,
    validate_column,
    validate_data,
    validate_filter_column,
    validate_filter_default,
    validate_format,
    validate_optional_text,
    validate_table_columns,
    validate_text,
)


class Dashboard:
    """A declarative Streamlit dashboard over one Pandas DataFrame.

    Register components with the ``add_*`` methods (each returns the
    dashboard, so calls can be chained), then call :meth:`run` from a script
    launched with ``streamlit run``. Nothing is rendered before ``run()``.

    Every component reads the same filtered DataFrame: sidebar filters are
    applied once per rerun, and KPIs, charts and tables all consume the
    result. The caller's DataFrame is never modified.

    Args:
        data: The prepared DataFrame. Column names must be unique strings.
        title: Page title.
        key: Namespace for widget keys; give each dashboard on a page its own.

    Raises:
        ConfigurationError: for invalid data, title or key.
    """

    def __init__(self, data: pd.DataFrame, title: str = "Dashboard", *, key: str = "main") -> None:
        self._data = validate_data(data)
        self._title = validate_text(title, "title")
        self._key = validate_text(key, "key")
        self._filters: list[FilterSpec] = []
        self._metrics: list[MetricSpec] = []
        self._charts: list[ChartSpec] = []
        self._tables: list[TableSpec] = []

    # -- registration ---------------------------------------------------

    def add_filter(
        self,
        column: str,
        *,
        label: str | None = None,
        default: Sequence[Hashable] | None = None,
    ) -> Dashboard:
        """Add a sidebar multiselect over ``column``.

        Options are the column's distinct non-null values in order of first
        appearance. ``default=None`` selects them all; otherwise pass the list
        of values selected on first load and after "Reset filters". Rows with
        a null in a filtered column are excluded.
        """
        column = validate_column(self._data, column)
        if any(spec.column == column for spec in self._filters):
            raise ConfigurationError(f"A filter on column {column!r} is already registered.")
        options = validate_filter_column(self._data, column)
        label = validate_optional_text(label, "label") or humanize(column)
        default_values = validate_filter_default(default, options, column)
        self._filters.append(FilterSpec(column=column, label=label, default=default_values))
        return self

    def add_kpi(
        self,
        column: str,
        *,
        agg: str = "sum",
        label: str | None = None,
        format: str | None = None,
    ) -> Dashboard:
        """Add a KPI card showing ``agg`` of ``column`` over the filtered data.

        ``agg`` is one of sum, mean, median, min, max, count, nunique.
        ``format`` is a Python format spec such as ``",.2f"``; by default
        counts and integer sums use ``",.0f"`` and everything else ``",.2f"``.
        """
        column = validate_column(self._data, column)
        agg = validate_aggregation(agg)
        validate_aggregatable(self._data, column, agg, "column")
        label = validate_optional_text(label, "label") or default_metric_label(column, agg)
        fmt = (
            default_metric_format(self._data, column, agg)
            if format is None
            else validate_format(format)
        )
        self._metrics.append(MetricSpec(column=column, agg=agg, label=label, format=fmt))
        return self

    def add_chart(
        self,
        kind: str,
        *,
        x: str,
        y: str,
        agg: str = "sum",
        title: str | None = None,
    ) -> Dashboard:
        """Add a ``"bar"``, ``"line"`` or ``"pie"`` chart of ``agg(y)`` by ``x``.

        Line charts need a numeric or datetime ``x`` and are sorted by it.
        ``y`` must be numeric unless ``agg`` is count or nunique.
        """
        validate_chart(self._data, kind, x, y, agg)
        title = validate_optional_text(title, "title") or default_chart_title(x, y, agg)
        self._charts.append(ChartSpec(kind=kind, x=x, y=y, agg=agg, title=title))
        return self

    def add_table(
        self, *, columns: Sequence[str] | None = None, title: str = "Data preview"
    ) -> Dashboard:
        """Add an interactive table of the filtered records (no aggregation)."""
        names = validate_table_columns(self._data, columns)
        title = validate_text(title, "title")
        self._tables.append(TableSpec(columns=names, title=title))
        return self

    # -- rendering --------------------------------------------------------

    def run(self) -> None:
        """Render the dashboard into the current Streamlit script run.

        Call it once, as the last line of a script started with
        ``streamlit run app.py``. It does not start a server.
        """
        from streamdash.renderer import render  # Streamlit is imported only when rendering.

        render(self._data, self.spec)

    # -- introspection ----------------------------------------------------

    @property
    def data(self) -> pd.DataFrame:
        """The DataFrame the dashboard was built from (not a copy; do not mutate)."""
        return self._data

    @property
    def title(self) -> str:
        return self._title

    @property
    def key(self) -> str:
        return self._key

    @property
    def spec(self) -> DashboardSpec:
        """An immutable snapshot of everything registered so far."""
        return DashboardSpec(
            title=self._title,
            key=self._key,
            filters=tuple(self._filters),
            metrics=tuple(self._metrics),
            charts=tuple(self._charts),
            tables=tuple(self._tables),
        )

    def __repr__(self) -> str:
        rows, columns = self._data.shape
        return (
            f"Dashboard(title={self._title!r}, key={self._key!r}, data={rows}x{columns}, "
            f"filters={len(self._filters)}, kpis={len(self._metrics)}, "
            f"charts={len(self._charts)}, tables={len(self._tables)})"
        )
