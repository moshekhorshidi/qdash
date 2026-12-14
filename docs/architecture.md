# StreamDash architecture

StreamDash is one in-process Python package. There is no backend, database, REST API
or front-end build: Streamlit hosts the Python runtime and the browser UI, and
StreamDash only decides what to draw.

## Components

```mermaid
flowchart TD
    A[Analyst app.py] --> B[Dashboard public API]
    A --> D[Prepared Pandas DataFrame]
    B --> S[Frozen component specs]
    S --> V[Validation]
    D --> V
    V --> R[Streamlit renderer]
    R --> F[Sidebar filter widgets]
    F --> E[Pure filtering engine]
    D --> E
    E --> FD[Shared filtered DataFrame]
    FD --> K[KPI aggregation]
    FD --> C[Chart aggregation]
    FD --> T[Table preview]
    C --> P[Plotly figure builder]
    K --> L[Automatic layout]
    P --> L
    T --> L
    L --> UI[Streamlit browser UI]
    UI -->|Filter change triggers rerun| A
```

| Module | Responsibility | Imports Streamlit |
|---|---|---|
| `dashboard.py` | Public facade: holds data and specs, validates registration, delegates `run()` | no (lazily, inside `run`) |
| `specs.py` | Frozen dataclasses, supported aggregations and chart kinds, default labels | no |
| `validation.py` | Schema, types, aggregations, defaults, formats, cardinality | no |
| `filters.py` | Option discovery, mask composition, selection reconciling | no |
| `metrics.py` | KPI aggregation, empty/null rules, formatting | no |
| `charts.py` | Grouped aggregation, Plotly figures | no |
| `renderer.py` | Widget keys, reset callback, layout, status messages | **yes** |
| `exceptions.py` | `StreamDashError`, `ConfigurationError`, `ChartDataError` | no |

Dependency direction: `dashboard` → `specs`, `validation`, `renderer`;
`renderer` → `filters`, `metrics`, `charts`, Streamlit; feature modules →
`specs`, Pandas, Plotly. No feature module imports the dashboard or renderer,
so everything except the renderer is testable without Streamlit.

## A rerun, step by step

```mermaid
sequenceDiagram
    actor User
    participant App as Analyst script
    participant Q as StreamDash
    participant St as Streamlit
    participant E as Filter engine
    User->>St: Open page or change a filter
    St->>App: Execute script
    App->>Q: Construct dashboard, register specs
    App->>Q: run()
    Q->>St: Sidebar multiselects with stable keys
    St-->>Q: Current selections
    Q->>E: apply_filters(original data, selections)
    E-->>Q: Filtered DataFrame
    Q->>St: KPIs, charts, tables
    St-->>User: Updated dashboard
```

1. `st.set_page_config(layout="wide")`, then the title.
2. For each filter: compute options from the **unfiltered** data (non-null, first-appearance order). If the widget key already exists in session state, intersect the stored selection with the current options; otherwise seed it with the configured default. The widget is then created without a `default=` argument, so Streamlit never sees two sources of truth.
3. The Reset button's `on_click` callback writes every filter's default back into session state. Callbacks run before the next rerun, so the widgets pick the values up.
4. `apply_filters` builds one boolean mask with `.isin()` per filter and returns a copy.
5. KPIs render in rows of up to three. If no rows remain, an info message is shown and charts are skipped.
6. Charts render in rows of up to two. A `ChartDataError` (pie with negative values) becomes a warning in place; a chart with nothing to plot becomes a caption.
7. Tables render the filtered rows with `st.dataframe`.

## Widget keys

| Widget | Key |
|---|---|
| Filter on `column` | `streamdash:{dashboard_key}:filter:{column}` |
| Reset button | `streamdash:{dashboard_key}:reset` |
| Chart *i* | `streamdash:{dashboard_key}:chart:{i}` |
| Table *i* | `streamdash:{dashboard_key}:table:{i}` |

`dashboard_key` defaults to `"main"`; give each dashboard on a page its own key.

## Decisions to review before release

- Name: `streamdash` for both pip and import (chosen 2026-12-14). It is free on PyPI but only reserved by the first upload.
- MIT license (proposed).
- Python 3.10+ support floor and the dependency floors (tested in CI with pandas 2.0.3, Streamlit 1.40.0, Plotly 5.18.0).
- Null handling in filtered columns, and rejecting filters with more than 1,000 options.
