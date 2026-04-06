"""Central configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Project root
ROOT_DIR = Path(__file__).parent.parent.parent.parent

# DuckDB
DUCKDB_PATH = Path(os.getenv("DUCKDB_PATH", str(ROOT_DIR / "data" / "player_pulse.duckdb")))

# Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = "claude-sonnet-4-5"

# Simulation parameters
SIM_NUM_PLAYERS = int(os.getenv("SIM_NUM_PLAYERS", "50000"))
SIM_START_DATE = os.getenv("SIM_START_DATE", "2026-01-01")
SIM_END_DATE = os.getenv("SIM_END_DATE", "2026-03-31")

# Raw events JSONL path
RAW_EVENTS_PATH = ROOT_DIR / "data" / "raw_events.jsonl"

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# dbt project path
DBT_PROJECT_DIR = ROOT_DIR / "dbt"
DBT_PROFILES_DIR = ROOT_DIR / "dbt"
