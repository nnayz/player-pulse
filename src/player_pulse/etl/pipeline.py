"""ETL pipeline orchestrator: ingest → validate → dbt transform."""

from __future__ import annotations

import subprocess
import sys

from loguru import logger

from player_pulse.config import DBT_PROFILES_DIR, DBT_PROJECT_DIR, LOG_LEVEL
from player_pulse.etl.ingest import ingest_jsonl
from player_pulse.etl.validate import run_validation


def run_dbt() -> bool:
    cmd = [
        sys.executable, "-m", "dbt", "run",
        "--project-dir", str(DBT_PROJECT_DIR),
        "--profiles-dir", str(DBT_PROFILES_DIR),
    ]
    logger.info(f"Running dbt: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False)
    if result.returncode != 0:
        logger.error("dbt run failed")
        return False
    logger.success("dbt run complete")
    return True


def run_dbt_test() -> bool:
    cmd = [
        sys.executable, "-m", "dbt", "test",
        "--project-dir", str(DBT_PROJECT_DIR),
        "--profiles-dir", str(DBT_PROFILES_DIR),
    ]
    result = subprocess.run(cmd, capture_output=False)
    return result.returncode == 0


def main(skip_dbt: bool = False) -> None:
    logger.remove()
    logger.add(lambda msg: print(msg, end=""), level=LOG_LEVEL, colorize=True)

    logger.info("=== Player Pulse ETL Pipeline ===")

    # Step 1: ingest raw events
    logger.info("Step 1/3: Ingesting raw events...")
    count = ingest_jsonl()
    logger.success(f"Ingested {count:,} events")

    # Step 2: validate
    logger.info("Step 2/3: Running tracking validation...")
    report = run_validation()
    if report.has_issues:
        logger.warning(f"Validation found {len(report.issues)} issue(s) — continuing anyway")
    else:
        logger.success("Validation passed")

    # Step 3: dbt transformations
    if not skip_dbt:
        logger.info("Step 3/3: Running dbt transformations...")
        success = run_dbt()
        if not success:
            logger.error("dbt failed — check dbt logs")
            sys.exit(1)
    else:
        logger.info("Step 3/3: Skipped (--skip-dbt)")

    logger.success("Pipeline complete.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-dbt", action="store_true")
    args = parser.parse_args()
    main(skip_dbt=args.skip_dbt)
