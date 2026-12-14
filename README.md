# StreamDash

**Build dashboards, not boilerplate.**

StreamDash turns a Pandas DataFrame into an interactive Streamlit dashboard. You
declare the filters, KPIs, charts and table; StreamDash wires every one of them to
the same filtered data. No widget code, layout code or session-state code.

[![CI](https://github.com/moshekhorshidi/streamdash/actions/workflows/ci.yml/badge.svg)](https://github.com/moshekhorshidi/streamdash/actions/workflows/ci.yml)
· Project site: https://moshekhorshidi.github.io/streamdash/

```python
import pandas as pd
import streamdash as sd

df = pd.read_csv("sales.csv", parse_dates=["Date"])
dash = sd.Dashboard(df, title="Sales Analytics")
dash.add_filter("Year", default=[2025])
dash.add_filter("Country")
dash.add_filter("Category")
dash.add_kpi("Revenue", agg="sum", label="Total revenue")
dash.add_kpi("Profit", agg="mean", label="Average profit")
dash.add_kpi("Orders", agg="sum", label="Total orders")
dash.add_chart("bar", x="Country", y="Revenue")
dash.add_chart("pie", x="Category", y="Revenue")
dash.add_chart("line", x="Date", y="Revenue")
dash.add_table()
dash.run()
```

```bash
streamlit run app.py
```

## Install

StreamDash is not on PyPI yet. Install from GitHub:

```bash
pip install git+https://github.com/moshekhorshidi/streamdash
```

Requires Python 3.10+, pandas 2.0+, Streamlit 1.40+ and Plotly 5.18+.

> **Coming to PyPI as `streamdash`.** Once it is released, install it with
> `pip install streamdash`. The import name is the same: `import streamdash`.

### Use it in another project's Docker image

Build the package once (creates `dist/streamdash-0.1.0-py3-none-any.whl`):

```bash
docker compose run --rm test python -m build --outdir dist .
```

**Option A: from the wheel file.** Copy the wheel into the other project
(for example `wheels/`) and install it like any pip package:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY wheels/ /tmp/wheels/
RUN pip install --no-cache-dir /tmp/wheels/streamdash-0.1.0-py3-none-any.whl
COPY app.py .
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
```

**Option B: straight from this folder, no copying.** Pass the library's path
as a named build context:

```dockerfile
COPY --from=streamdash pyproject.toml README.md LICENSE /tmp/streamdash/
COPY --from=streamdash src /tmp/streamdash/src
RUN pip install --no-cache-dir /tmp/streamdash && rm -rf /tmp/streamdash
```

```bash
docker build --build-context streamdash=/path/to/streamdash -t my-app .
```

Either way, `docker run --rm my-app pip show streamdash` lists the package
and `import streamdash` works in the app.

## How it works

Streamlit reruns your script after every widget interaction. On each run,
StreamDash reads the sidebar selections, filters your original DataFrame once, and
gives the result to every KPI, chart and table.

- Values selected **within** one filter are OR-ed; **different** filters are AND-ed.
- An empty selection matches no rows: KPIs show `0` or `N/A`, charts are left out, the table is empty.
- Filter options never include nulls, so a row with a null in a *filtered* column is excluded. Unfiltered columns keep their nulls.
- Your DataFrame is never modified.
- Widget state survives reruns under stable keys (`streamdash:{key}:filter:{column}`). **Reset filters** restores every configured default.

## API

| Method | What it adds |
|---|---|
| `sd.Dashboard(data, title="Dashboard", *, key="main")` | A dashboard over one DataFrame with unique string column names |
| `add_filter(column, *, label=None, default=None)` | Sidebar multiselect; `default=None` selects every option |
| `add_kpi(column, *, agg="sum", label=None, format=None)` | KPI card |
| `add_chart(kind, *, x, y, agg="sum", title=None)` | `"bar"`, `"line"` or `"pie"` chart of `agg(y)` grouped by `x` |
| `add_table(*, columns=None, title="Data preview")` | Interactive table of the filtered rows |
| `run()` | Renders the page into the current Streamlit run; returns `None` |

Every `add_*` method validates immediately, raises `streamdash.ConfigurationError`
(a `ValueError`) on bad input, and returns the dashboard so calls can chain.
`import streamdash` has no UI side effects and does not import Streamlit.

**Aggregations:** `sum`, `mean`, `median`, `min`, `max` need a numeric column;
`count` (non-null cells) and `nunique` work on any column. With no rows, `sum`,
`count` and `nunique` are `0` and the rest are `N/A`. An all-null column gives
`N/A` for everything except `count`/`nunique`.

**Formats:** `format` is a Python format spec such as `",.2f"`, `",.0f"` or
`".1%"`. By default, counts and sums/min/max of integer columns use `",.0f"`;
everything else uses `",.2f"`.

**Charts:** bars are vertical with `x` as categories in order of first
appearance. Line charts need a numeric or datetime `x` (parse dates first) and
are sorted by it. Pie charts need non-negative values with a positive total;
otherwise a warning replaces the chart and the rest of the page still renders.

**Layout (fixed in v0.1):** filters in the sidebar with a Reset button; up to
three KPIs per row; up to two charts per row; tables below, full width.

## Examples

| App | What it shows |
|---|---|
| [`examples/sales_app.py`](examples/sales_app.py) | The quick start on 288 rows of synthetic sales data |
| [`examples/stock_app.py`](examples/stock_app.py) | The original [Stock_Dashboard](https://github.com/moshekhorshidi/Stock_Dashboard) rebuilt in about 15 lines; reproduces its total (3,724) and median (514) |

```bash
streamlit run examples/sales_app.py
```

## Docker

```bash
docker compose up demo          # sales example   → http://localhost:8501
docker compose up stock         # Stock_Dashboard → http://localhost:8502
docker compose run --rm test    # ruff + pytest
docker compose up site          # project site    → http://localhost:8000
```

## Development

```bash
python -m pip install -e '.[dev]'
python -m pytest             # unit tests + Streamlit AppTest integration tests
ruff check . && ruff format --check .
python -m build && python -m twine check dist/*
```

The pure modules (`filters`, `metrics`, `charts`, `validation`) are tested with
plain pytest. `tests/test_app.py` drives real Streamlit reruns with `AppTest`:
changing filters, empty selections, reset, changed source data, session
isolation, and both example apps end to end.

The project site lives in [`site/`](site/) and is deployed to GitHub Pages by
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) (Settings → Pages →
Source: GitHub Actions). See [`docs/architecture.md`](docs/architecture.md) for
the module design.

## Limitations (v0.1)

- One DataFrame and one dashboard page; fixed automatic layout.
- Categorical multiselect filters only, with at most 1,000 options each; options come from the unfiltered data (no cascading).
- **Filters are not security.** Pass StreamDash only the rows the viewer is allowed to see.
- Large data is expensive to render: pre-aggregate or sample first.
- No telemetry, no network calls, no `eval`/`query` strings: filtering uses `.isin()`.

Planned later: date and numeric range filters, cascading filters, horizontal
bars, user-selectable axes, custom sections and themes, CSV/Excel/SQL helpers,
multipage apps.

## License

MIT (proposed, pending owner review). See [LICENSE](LICENSE).
