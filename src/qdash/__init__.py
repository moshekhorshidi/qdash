"""QDash: declarative Streamlit dashboards for Pandas DataFrames.

>>> import qdash as qd
>>> dash = qd.Dashboard(df, title="Sales")      # doctest: +SKIP
>>> dash.add_filter("Country").add_kpi("Revenue").add_table()  # doctest: +SKIP
>>> dash.run()                                  # doctest: +SKIP

Importing the package has no UI side effects and does not import Streamlit.
"""

from qdash.dashboard import Dashboard
from qdash.exceptions import ChartDataError, ConfigurationError, QDashError

__all__ = ["ChartDataError", "ConfigurationError", "Dashboard", "QDashError", "__version__"]
__version__ = "0.1.0"
