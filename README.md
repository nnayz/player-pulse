# Player Pulse

> AI-native game analytics platform for **Empire Clash** — a fictional free-to-play online game.

[![Python](https://img.shields.io/badge/python-3.12.11-blue.svg)](https://python.org)
[![uv](https://img.shields.io/badge/package%20manager-uv-purple.svg)](https://github.com/astral-sh/uv)
[![DuckDB](https://img.shields.io/badge/warehouse-DuckDB-yellow.svg)](https://duckdb.org)
[![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-red.svg)](https://streamlit.io)
[![LangChain](https://img.shields.io/badge/agent-LangChain-green.svg)](https://langchain.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Why this exists

I built Player Pulse as a portfolio project for my MSc Data Science degree to demonstrate an end-to-end modern data stack with an AI agent layer. It covers synthetic data generation, ETL pipelines, dbt transformations, a Streamlit analytics dashboard, and a natural-language SQL agent powered by Claude — all running locally with no cloud dependencies.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Player Pulse                             │
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │   Generator  │───▶│  ETL + dbt   │───▶│   DuckDB         │  │
│  │  (50k users  │    │  (ingest,    │    │   Warehouse      │  │
│  │   90 days)   │    │   validate,  │    │  (raw + marts)   │  │
│  └──────────────┘    │   transform) │    └────────┬─────────┘  │
│                      └──────────────┘             │            │
│                                                   ▼            │
│  ┌────────────────────────────────────────────────────────┐    │
│  │                  Streamlit Dashboard                   │    │
│  │  Overview │ Retention │ Funnels │ Monetization │ AI │Seg│   │
│  └─────────────────────────────┬──────────────────────────┘    │
│                                │                               │
│                    ┌───────────▼──────────┐                   │
│                    │   LangChain Agent    │                   │
│                    │   (claude-sonnet-4-5)│                   │
│                    │   SQL tools + NL     │                   │
│                    └──────────────────────┘                   │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.12.11 |
| Package manager | uv |
| Warehouse | DuckDB |
| Transformations | dbt-duckdb |
| Data processing | Polars + Pandas |
| Dashboard | Streamlit + Plotly |
| AI Agent | LangChain + Anthropic Claude |
| Validation | Pydantic v2 |
| Segmentation | scikit-learn (K-means) |
| Testing | pytest |
| Linting | ruff |
| Containerisation | Docker + docker-compose |
| CI | GitHub Actions |

## Features

- **Synthetic data generator** — produces 3-5M realistic events for 50,000 players with six personas (whale, dolphin, minnow, f2p_engaged, f2p_casual, churner) over a 90-day window
- **Intentional data quality issues** — missing fields, malformed timestamps, a 6-hour IAP blackout window, duplicate IDs — so the validation layer has real work to do
- **ETL pipeline** — ingests raw JSONL into DuckDB, validates tracking quality, runs dbt to build clean marts
- **Analytics dashboard** — retention curves, funnel analysis, ARPU/ARPPU, cohort heatmaps, player segmentation
- **AI analyst agent** — ask natural-language questions; the agent writes SQL, runs it, and explains the results
- **Personalization engine** — K-means segments players, rule-based offer recommender per segment

## Quick Start

```bash
# Install dependencies
uv sync

# Copy and fill in env vars
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY

# Generate synthetic data (~3-5M events, takes a few minutes)
uv run python -m player_pulse.generator.simulate

# Run the ETL pipeline (ingest -> validate -> dbt transform)
uv run python -m player_pulse.etl.pipeline

# Launch the dashboard
uv run streamlit run src/player_pulse/dashboard/app.py
```

### Docker

```bash
docker-compose up --build
# Dashboard available at http://localhost:8501
```

## Example AI Agent Questions

The **Ask AI** page lets you query the warehouse in plain English. Here are five questions it handles well:

1. **"What was DAU last week?"**
   > Queries `fct_sessions` grouped by date for last 7 days, returns a bar chart of daily active users averaging ~12,400/day.

2. **"Which acquisition channel has the best D7 retention?"**
   > Joins `mart_retention` with `dim_players`, returns a table showing organic search at 38% D7 retention vs paid social at 22%.

3. **"Did anything weird happen with purchases in March?"**
   > Detects the 6-hour IAP blackout window on 2026-03-14, reports zero `iap_completed` events between 02:00-08:00 UTC.

4. **"Who are our top 10 spenders and what's their favourite content?"**
   > Joins `fct_purchases` + `fct_sessions` + `dim_players`, returns top spenders with their most-played level IDs and session counts.

5. **"What's the conversion rate from tutorial to first purchase?"**
   > Uses the tutorial funnel mart, shows ~8.3% of users who completed tutorial step 5 made a purchase within 7 days.

## Project Structure

```
player-pulse/
├── src/player_pulse/
│   ├── generator/       # Synthetic event generation
│   ├── schema/          # Pydantic event models
│   ├── etl/             # Ingest, validate, orchestrate
│   ├── analytics/       # Retention, funnels, monetization, cohorts
│   ├── agent/           # LangChain SQL agent
│   ├── personalization/ # K-means segments + offer rules
│   └── dashboard/       # Streamlit multi-page app
├── dbt/                 # dbt models (staging + marts)
├── tests/               # pytest test suite
├── scripts/             # Helper shell scripts
└── docs/                # Architecture + event schema docs
```

## Screenshots

![Overview Dashboard](docs/screenshots/overview.png)
![Retention Heatmap](docs/screenshots/retention.png)
![Ask AI](docs/screenshots/ask_ai.png)
![Personalization](docs/screenshots/personalization.png)

## Tech Notes

- **DuckDB** was chosen over Postgres/SQLite because it's embedded (no server), columnar (fast analytics queries), and supports Parquet/JSONL natively.
- **uv** replaces pip + virtualenv + pip-tools with a single fast tool. `uv.lock` pins the full dependency graph.
- **dbt-duckdb** lets me use real dbt features (tests, documentation, lineage) without a cloud warehouse.
- **Polars** handles the high-volume event processing in the generator; Pandas is used where library compatibility requires it.
- The **AI agent** uses LangChain's tool-calling loop to list tables, inspect schemas, and run read-only SQL.

## License

MIT

<!-- updated Apr 7: persona distributions documented in docs/event_schema.md -->
