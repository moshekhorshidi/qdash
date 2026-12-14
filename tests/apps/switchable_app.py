"""Test app whose data changes with a session-state switch.

The test sets ``st.session_state["variant"]`` to change the source data
between reruns, and reads back ``unchanged`` to check the caller's
DataFrame was not modified by ``run()``.
"""

import pandas as pd
import streamlit as st

import streamdash as sd

variant = st.session_state.get("variant", "original")
if variant == "original":
    df = pd.DataFrame(
        {
            "Country": ["Israel", "USA", "UK", "Israel", "USA", "UK"],
            "Category": [
                "Electronics",
                "Electronics",
                "Clothing",
                "Clothing",
                "Furniture",
                "Furniture",
            ],
            "Revenue": [42000, 58000, 32000, 18000, 45000, 25000],
            "Profit": [6000, 9500, 4200, -1500, 7800, -25000],
        }
    )
else:  # UK disappears from the source
    df = pd.DataFrame(
        {
            "Country": ["Israel", "USA", "France"],
            "Category": ["Electronics", "Electronics", "Clothing"],
            "Revenue": [1, 2, 3],
            "Profit": [1, 1, 1],
        }
    )

before = df.copy(deep=True)
dash = sd.Dashboard(df, title="Switchable")
dash.add_filter("Country", default=["Israel", "UK"] if variant == "original" else ["Israel"])
dash.add_filter("Category")
dash.add_kpi("Revenue", agg="sum", label="Revenue")
dash.add_kpi("Profit", agg="mean", label="Avg profit")
dash.add_kpi("Country", agg="count", label="Rows")
dash.add_chart("bar", x="Country", y="Revenue")
dash.add_chart("pie", x="Category", y="Profit", title="Profit mix")
dash.add_table()
dash.run()
st.session_state["unchanged"] = df.equals(before)
