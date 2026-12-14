"""Chart aggregation and Plotly figure building: no Streamlit.

A chart groups the filtered data by ``x`` and aggregates ``y`` within each
group (``dropna=True``, ``observed=True``, ``sort=False``). Groups whose
aggregate is undefined are dropped. Line charts are then sorted by ``x``.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pandas.api import types as ptypes

from streamdash.exceptions import ChartDataError
from streamdash.specs import ChartSpec


def value_column(x: str, y: str, agg: str) -> str:
    """Name of the aggregated column in :func:`aggregate_chart`'s result.

    It is ``y`` itself, unless ``x`` and ``y`` are the same column (a
    frequency chart such as ``count`` of ``Country`` by ``Country``).
    """
    return y if y != x else f"{y} ({agg})"


def aggregate_chart(data: pd.DataFrame, x: str, y: str, agg: str, kind: str) -> pd.DataFrame:
    """Return one row per non-null ``x`` group with the aggregated ``y``.

    The result has two columns: ``x`` and :func:`value_column`.
    """
    grouped = data.groupby(x, dropna=True, observed=True, sort=False)[y]
    if agg == "sum":
        series = grouped.sum(min_count=1)
    elif agg in {"mean", "median", "min", "max", "count", "nunique"}:
        series = getattr(grouped, agg)()
    else:
        raise ValueError(f"Unsupported aggregation {agg!r}")

    name = value_column(x, y, agg)
    result = pd.DataFrame({x: series.index, name: series.to_numpy()})
    result = result.dropna(subset=[name])
    if kind == "line":
        result = result.sort_values(x, kind="stable")
    return result.reset_index(drop=True)


def build_figure(data: pd.DataFrame, spec: ChartSpec) -> go.Figure | None:
    """Build the Plotly figure for ``spec``, or ``None`` if nothing can be plotted.

    Raises :class:`~streamdash.exceptions.ChartDataError` when a pie chart would
    need negative slices or has no positive total.
    """
    frame = aggregate_chart(data, spec.x, spec.y, spec.agg, spec.kind)
    if frame.empty:
        return None

    name = value_column(spec.x, spec.y, spec.agg)
    y_label = spec.y if spec.agg == "sum" else f"{spec.y} ({spec.agg})"
    labels = {name: y_label}

    if spec.kind == "bar":
        figure = px.bar(frame, x=spec.x, y=name, title=spec.title, labels=labels)
        if not ptypes.is_datetime64_any_dtype(frame[spec.x]):
            figure.update_xaxes(type="category")
    elif spec.kind == "line":
        figure = px.line(frame, x=spec.x, y=name, title=spec.title, labels=labels, markers=True)
    elif spec.kind == "pie":
        values = frame[name]
        if (values < 0).any():
            raise ChartDataError(
                f"Pie chart '{spec.title}' cannot be drawn: the {spec.agg} of '{spec.y}' "
                f"is negative for at least one '{spec.x}' group. Use a bar chart instead."
            )
        if values.sum() <= 0:
            raise ChartDataError(
                f"Pie chart '{spec.title}' cannot be drawn: the {spec.agg} of '{spec.y}' "
                "has no positive total for the current filters."
            )
        figure = px.pie(frame, names=spec.x, values=name, title=spec.title, labels=labels)
    else:
        raise ValueError(f"Unsupported chart kind {spec.kind!r}")

    figure.update_layout(margin={"l": 8, "r": 8, "t": 56, "b": 8})
    return figure
