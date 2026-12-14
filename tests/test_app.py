"""Streamlit integration tests: real reruns through AppTest."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from streamdash.renderer import EMPTY_MESSAGE, filter_key, reset_key

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent / "examples"
TIMEOUT = 60

COUNTRY = filter_key("main", "Country")
CATEGORY = filter_key("main", "Category")
RESET = reset_key("main")


def metrics(at: AppTest) -> dict[str, str]:
    return {metric.label: metric.value for metric in at.metric}


@pytest.fixture
def app() -> AppTest:
    at = AppTest.from_file(str(HERE / "apps" / "switchable_app.py"), default_timeout=TIMEOUT)
    return at.run()


def test_initial_render_uses_configured_defaults(app):
    assert not app.exception
    assert app.title[0].value == "Switchable"
    assert app.multiselect(key=COUNTRY).value == ["Israel", "UK"]
    assert app.multiselect(key=CATEGORY).value == ["Electronics", "Clothing", "Furniture"]
    assert metrics(app) == {"Revenue": "117,000", "Avg profit": "-4,075.00", "Rows": "4"}
    assert len(app.dataframe[0].value) == 4
    assert app.session_state["unchanged"] is True


def test_changing_a_filter_updates_every_component(app):
    app.multiselect(key=COUNTRY).set_value(["USA"]).run()
    assert metrics(app)["Revenue"] == "103,000"
    assert metrics(app)["Rows"] == "2"
    assert app.dataframe[0].value["Country"].unique().tolist() == ["USA"]

    app.multiselect(key=CATEGORY).unselect("Furniture").run()
    assert metrics(app) == {"Revenue": "58,000", "Avg profit": "9,500.00", "Rows": "1"}


def test_empty_selection_shows_message_and_na(app):
    app.multiselect(key=COUNTRY).set_value([]).run()
    assert not app.exception
    assert [info.value for info in app.info] == [EMPTY_MESSAGE]
    assert metrics(app) == {"Revenue": "0", "Avg profit": "N/A", "Rows": "0"}
    assert app.dataframe[0].value.empty
    assert app.session_state["unchanged"] is True


def test_reset_restores_defaults(app):
    app.multiselect(key=COUNTRY).set_value(["USA"]).run()
    app.multiselect(key=CATEGORY).set_value(["Clothing"]).run()
    app.button(key=RESET).click().run()
    assert app.multiselect(key=COUNTRY).value == ["Israel", "UK"]
    assert app.multiselect(key=CATEGORY).value == ["Electronics", "Clothing", "Furniture"]
    assert metrics(app)["Revenue"] == "117,000"


def test_negative_pie_warns_and_page_still_renders(app):
    assert len(app.warning) == 1
    assert "Profit mix" in app.warning[0].value
    assert len(app.metric) == 3
    assert len(app.dataframe) == 1


def test_changed_source_categories_are_reconciled(app):
    app.multiselect(key=COUNTRY).set_value(["UK", "USA"]).run()
    app.session_state["variant"] = "changed"
    app.run()
    assert not app.exception
    assert app.multiselect(key=COUNTRY).options == ["Israel", "USA", "France"]
    assert app.multiselect(key=COUNTRY).value == ["USA"]  # UK no longer exists
    assert metrics(app)["Revenue"] == "2"


def test_sessions_are_isolated():
    first = AppTest.from_file(str(HERE / "apps" / "switchable_app.py"), default_timeout=TIMEOUT)
    second = AppTest.from_file(str(HERE / "apps" / "switchable_app.py"), default_timeout=TIMEOUT)
    first.run()
    second.run()
    first.multiselect(key=COUNTRY).set_value(["USA"]).run()
    second.run()
    assert metrics(first)["Revenue"] == "103,000"
    assert metrics(second)["Revenue"] == "117,000"


def test_sales_example_end_to_end():
    at = AppTest.from_file(str(EXAMPLES / "sales_app.py"), default_timeout=TIMEOUT).run()
    assert not at.exception
    assert at.title[0].value == "Sales Analytics"
    assert at.multiselect(key=filter_key("main", "Year")).value == [2025]
    assert [m.label for m in at.metric] == ["Total revenue", "Average profit", "Total orders"]
    assert len(at.dataframe[0].value) == 144  # 12 months x 4 countries x 3 categories
    assert not at.warning


def test_stock_example_reproduces_original_metrics():
    at = AppTest.from_file(str(EXAMPLES / "stock_app.py"), default_timeout=TIMEOUT).run()
    assert not at.exception
    assert [m.value for m in at.metric] == ["3,724", "532.00", "514.00"]
    assert len(at.dataframe[0].value) == 7
