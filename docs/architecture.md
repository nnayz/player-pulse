# Architecture

## Overview

Player Pulse follows a classic medallion architecture with an AI agent layer on top.

```
Raw Layer (DuckDB raw schema)
    ↓  ETL ingest
Staging Layer (dbt views)
    ↓  dbt transformations
Marts Layer (dbt tables)
    ↓  analytics queries
Dashboard (Streamlit) + AI Agent (LangChain)
```

## Components

### Data Generator (`src/player_pulse/generator/`)

Produces synthetic JSONL events for 50,000 players over 90 days. Six player personas drive different behavioural patterns. Deliberately injects data quality issues to test the validation layer.

### ETL Pipeline (`src/player_pulse/etl/`)

1. **Ingest** (`ingest.py`) — reads JSONL into `raw.events` using DuckDB's native NDJSON reader
2. **Validate** (`validate.py`) — checks for missing fields, bad timestamps, duplicates, and IAP blackout windows
3. **Pipeline** (`pipeline.py`) — orchestrates ingest + validate + dbt run

### dbt Models (`dbt/`)

- **Staging**: `stg_events` — deduplicates, type-casts, parses JSON fields
- **Marts**: `dim_players`, `fct_sessions`, `fct_purchases`, `mart_retention`

### Analytics (`src/player_pulse/analytics/`)

Python functions that query the mart layer for specific KPIs used by the dashboard.

### AI Agent (`src/player_pulse/agent/`)

LangChain ReAct agent backed by `claude-sonnet-4-5`. Exposes three tools:
- `list_tables` — introspect available tables
- `describe_table` — get column schema
- `run_sql` — execute read-only SELECT queries

### Dashboard (`src/player_pulse/dashboard/`)

Streamlit multi-page app. Each page is a standalone `.py` file in `pages/`.

### Personalization (`src/player_pulse/personalization/`)

K-means clustering (k=4) on player behavioural features produces segments. Rule-based offer recommender assigns offers per segment.

## Data Flow

```
simulate.py
    → data/raw_events.jsonl
    → etl/ingest.py → raw.events (DuckDB)
    → etl/validate.py → ValidationReport
    → dbt run → staging.stg_events → main.dim_players / fct_* / mart_*
    → dashboard pages query main.* tables
    → agent queries main.* tables via run_sql tool
```

## Design Decisions

- **DuckDB** over Postgres: no server, columnar storage, fast analytical queries, NDJSON support
- **uv** over pip: 10-100x faster installs, built-in lockfile, venv management
- **Polars** in generator, Pandas in analytics: Polars is faster for bulk generation; Pandas integrates better with Streamlit/Plotly
- **No feature store**: segmentation is recomputed on-demand (acceptable for 50k players)
- **Read-only agent**: the agent can't modify data — safe to expose to stakeholders
