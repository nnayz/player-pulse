#!/usr/bin/env bash
# Generate synthetic player data and run the full ETL pipeline
set -euo pipefail

echo "=== Player Pulse: Seed Data Script ==="

echo "Step 1: Generating synthetic events (this may take a few minutes)..."
uv run python -m player_pulse.generator.simulate

echo ""
echo "Step 2: Running ETL pipeline (ingest + validate + dbt)..."
uv run python -m player_pulse.etl.pipeline

echo ""
echo "Done! Launch the dashboard with:"
echo "  uv run streamlit run src/player_pulse/dashboard/app.py"
