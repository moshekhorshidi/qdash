# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.0] - Unreleased

### Added
- `Dashboard` facade with `add_filter`, `add_kpi`, `add_chart`, `add_table` and `run`.
- Global filtering engine: OR within a filter, AND across filters, empty selection matches nothing, nulls excluded from filtered columns.
- KPI aggregations `sum`, `mean`, `median`, `min`, `max`, `count`, `nunique` with explicit empty and all-null rules (`N/A`, never a misleading zero).
- Bar, line and pie charts with Plotly; pie charts with negative values show a warning instead of failing the page.
- Automatic layout: sidebar filters with Reset, up to three KPIs and two charts per row, tables below.
- Registration-time validation raising `ConfigurationError` with column-level diagnostics.
- Stable widget keys and reconciliation of persisted selections when the data changes.
- Examples: synthetic sales dashboard and the original Stock_Dashboard regression app.
- Unit tests and Streamlit `AppTest` integration tests; CI on Python 3.10–3.13 plus minimum dependencies; Dockerfile and Compose setup; GitHub Pages project site.

### Differences from the v0.1 specification
- Renamed from QDash, the specification's working name, to StreamDash. `qdash` is already taken on PyPI, and `streamdash` keeps the pip name and the import name the same.
- `add_kpi(format=None)` picks `",.0f"` for counts and integer sums/min/max and `",.2f"` otherwise, instead of always defaulting to `",.2f"` (so order counts don't render as `550.00`).
- `ChartDataError` was added alongside `StreamDashError` and `ConfigurationError` for runtime chart problems.
- `Dashboard.spec` exposes an immutable snapshot of the registered components.
