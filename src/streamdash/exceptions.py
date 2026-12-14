"""Exceptions raised by StreamDash.

Every error StreamDash raises on purpose derives from :class:`StreamDashError`, so an
application can catch all of them with one ``except`` clause.
"""

from __future__ import annotations


class StreamDashError(Exception):
    """Base class for every error raised by StreamDash."""


class ConfigurationError(StreamDashError, ValueError):
    """A dashboard was configured with an invalid argument.

    Raised at registration time (``Dashboard(...)`` and every ``add_*`` call),
    never in the middle of rendering. Messages name the offending column or
    argument, never record values from the data.
    """


class ChartDataError(StreamDashError):
    """A registered chart cannot be drawn from the current filtered data.

    The renderer shows this as a warning in place of the chart, and the rest
    of the page still renders. Example: a pie chart whose slices would be
    negative for the current filter selection.
    """
