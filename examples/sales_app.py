"""Sales analytics: the StreamDash quick start on synthetic data.

streamlit run examples/sales_app.py
"""

from pathlib import Path

import pandas as pd

import streamdash as sd

df = pd.read_csv(Path(__file__).parent / "data" / "sales.csv", parse_dates=["Date"])

dash = sd.Dashboard(df, title="Sales Analytics")
dash.add_filter("Year", default=[2025], label="Reporting year")
dash.add_filter("Country")
dash.add_filter("Category")
dash.add_kpi("Revenue", agg="sum", label="Total revenue")
dash.add_kpi("Profit", agg="mean", label="Average profit")
dash.add_kpi("Orders", agg="sum", label="Total orders")
dash.add_chart("bar", x="Country", y="Revenue", title="Revenue by country")
dash.add_chart("pie", x="Category", y="Revenue", title="Revenue by category")
dash.add_chart("line", x="Date", y="Revenue", title="Monthly revenue")
dash.add_table()
dash.run()
