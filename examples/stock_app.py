"""The original Stock_Dashboard, rebuilt with StreamDash.

    streamlit run examples/stock_app.py

Uses the 7-row export from the original project unchanged. With every filter
selected the KPIs read: total 3,724, average 532.00, median 514.00.
"""

from pathlib import Path

import pandas as pd

import streamdash as sd

df = pd.read_csv(Path(__file__).parent / "data" / "stock.csv")
stock = "NEW_TARGET_RANGE_TOP_BOUNDARY"
store = "STORE_TO_ANALYZE_AND_REPLICATE_MARKTING"

app = sd.Dashboard(df, title="Inventory Stock Dashboard")
for column in ["ON_YEAR", "THE_QUARTER_TO_MATCH_AND_ANALYZE", "ON_MONTH", store]:
    app.add_filter(column)
for agg in ["sum", "mean", "median"]:
    app.add_kpi(stock, agg=agg)
app.add_chart("bar", x=store, y=stock)
app.add_chart("pie", x=store, y=stock)
app.add_table()
app.run()
