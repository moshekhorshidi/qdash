"""StreamDash: declarative Streamlit dashboards for Pandas DataFrames.

>>> import streamdash as sd
>>> dash = sd.Dashboard(df, title="Sales")      # doctest: +SKIP
>>> dash.add_filter("Country").add_kpi("Revenue").add_table()  # doctest: +SKIP
>>> dash.run()                                  # doctest: +SKIP

Importing the package has no UI side effects and does not import Streamlit.
"""

from streamdash.dashboard import Dashboard
from streamdash.exceptions import ChartDataError, ConfigurationError, StreamDashError

__all__ = ["ChartDataError", "ConfigurationError", "Dashboard", "StreamDashError", "__version__"]
__version__ = "0.1.0"
