#!/usr/bin/env bash
# Run only the ETL pipeline (assumes raw_events.jsonl already exists)
set -euo pipefail

echo "Running ETL pipeline..."
uv run python -m player_pulse.etl.pipeline "$@"
