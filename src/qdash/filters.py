"""The global filtering engine: pure Pandas, no Streamlit.

Semantics (documented and tested):

* Values selected within one filter are OR-ed; different filters are AND-ed.
* An empty selection for a filter matches no rows.
* With no filters registered, every row passes.
* Filter options exclude nulls, so a row whose value is null in a *filtered*
  column never passes that filter, even with every option selected. Columns
  that are not filtered keep their nulls.
* The input DataFrame is never modified; a new DataFrame is returned.

Cost is roughly O(rows x filters) before any grouping or rendering.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping

import pandas as pd


def filter_options(data: pd.DataFrame, column: str) -> list[Hashable]:
    """Distinct non-null values of ``column`` in order of first appearance.

    Values come back as Python scalars (``int``, ``float``, ``str``,
    ``pandas.Timestamp`` …) rather than NumPy scalars, so they compare and
    display predictably in widgets.
    """
    return data[column].dropna().drop_duplicates().tolist()


def apply_filters(data: pd.DataFrame, selections: Mapping[str, Iterable[Hashable]]) -> pd.DataFrame:
    """Return the rows of ``data`` that satisfy every selection.

    ``selections`` maps a column name to the values allowed in it.
    """
    mask = pd.Series(True, index=data.index, dtype=bool)
    for column, values in selections.items():
        mask &= data[column].isin(list(values))
    return data.loc[mask].copy()


def reconcile_selection(
    selection: Iterable[Hashable], options: Iterable[Hashable]
) -> list[Hashable]:
    """Keep only the selected values that are still valid options.

    Used when the source data changes between reruns: a value persisted in
    session state that no longer exists in the data is dropped, and the
    remaining order is preserved.
    """
    allowed = list(options)
    kept: list[Hashable] = []
    for value in selection:
        if value in allowed and value not in kept:
            kept.append(value)
    return kept
