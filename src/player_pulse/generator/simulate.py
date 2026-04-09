"""CLI entrypoint for synthetic Empire Clash event generation."""

from __future__ import annotations

import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
from loguru import logger

from player_pulse.config import (
    RAW_EVENTS_PATH,
    SIM_END_DATE,
    SIM_NUM_PLAYERS,
    SIM_START_DATE,
)
from player_pulse.generator.events import (
    generate_registration_event,
    generate_session_events,
    inject_data_quality_issues,
    new_id,
)
from player_pulse.generator.personas import PERSONA_DISTRIBUTION, PERSONAS, PersonaName


def _pick_persona(rng: random.Random) -> PersonaName:
    names = list(PERSONA_DISTRIBUTION.keys())
    weights = list(PERSONA_DISTRIBUTION.values())
    return rng.choices(names, weights=weights)[0]  # type: ignore[return-value]


def simulate(
    num_players: int,
    start_date: str,
    end_date: str,
    output_path: Path,
    seed: int = 42,
) -> int:
    rng = random.Random(seed)
    np.random.seed(seed)

    sim_start = datetime.fromisoformat(start_date).replace(tzinfo=UTC)
    sim_end = datetime.fromisoformat(end_date).replace(tzinfo=UTC)
    sim_days = (sim_end - sim_start).days

    output_path.parent.mkdir(parents=True, exist_ok=True)
    total_events = 0

    logger.info(f"Simulating {num_players:,} players over {sim_days} days → {output_path}")

    with output_path.open("w") as f:
        for player_idx in range(num_players):
            if player_idx % 5000 == 0:
                logger.info(f"  {player_idx:,}/{num_players:,} players processed...")

            player_id = new_id()
            persona_name = _pick_persona(rng)
            persona = PERSONAS[persona_name]

            # registration date — spread across sim window (weighted toward start)
            reg_offset_days = int(rng.betavariate(1, 4) * sim_days)
            reg_date = sim_start + timedelta(days=reg_offset_days)

            session_id = new_id()
            reg_ts = reg_date + timedelta(
                hours=rng.randint(6, 22),
                minutes=rng.randint(0, 59),
            )

            player_events: list[dict] = []
            player_events.append(
                generate_registration_event(player_id, reg_ts, session_id)
            )

            # simulate day-by-day after registration
            churned = False
            current_level = 1
            tutorial_step = 0
            current_day = reg_date + timedelta(days=1)

            while current_day <= sim_end and not churned:
                if rng.random() < persona.daily_churn_prob:
                    churned = True
                    churn_ts = current_day + timedelta(hours=rng.randint(0, 23))
                    ev = {
                        "event_id": new_id(),
                        "player_id": player_id,
                        "event_name": "player_churned",
                        "event_timestamp": churn_ts.isoformat(),
                        "session_id": new_id(),
                        "app_version": "1.2.1",
                        "platform": rng.choices(["ios", "android", "pc"], [0.45, 0.45, 0.10])[0],
                        "country": "US",
                    }
                    player_events.append(ev)
                    break

                # sessions per day
                mean_sessions, std_sessions = persona.sessions_per_day
                num_sessions = max(0, int(np.random.normal(mean_sessions, std_sessions)))

                for _ in range(num_sessions):
                    session_id = new_id()
                    session_start = current_day + timedelta(
                        hours=rng.randint(6, 23),
                        minutes=rng.randint(0, 59),
                    )
                    is_first = current_level == 1 and tutorial_step < 10
                    session_events = generate_session_events(
                        player_id,
                        session_id,
                        session_start,
                        persona,
                        current_level,
                        is_first,
                        tutorial_step,
                    )
                    player_events.extend(session_events)

                    # advance level estimate
                    completions = sum(
                        1 for e in session_events if e.get("event_name") == "level_completed"
                    )
                    current_level = min(current_level + completions, persona.max_level)

                    # advance tutorial
                    if is_first:
                        tutorial_steps_done = [
                            e for e in session_events
                            if e.get("event_name") == "tutorial_step" and e.get("completed")
                        ]
                        if tutorial_steps_done:
                            tutorial_step = max(
                                e.get("step_number", tutorial_step)
                                for e in tutorial_steps_done
                            )

                current_day += timedelta(days=1)

            # inject DQ issues into this player's events
            player_events = inject_data_quality_issues(player_events, rng)

            for ev in player_events:
                f.write(json.dumps(ev) + "\n")
                total_events += 1

    logger.info(f"Done. Generated {total_events:,} total events.")
    return total_events


def main() -> None:
    from player_pulse.config import LOG_LEVEL
    logger.remove()
    logger.add(lambda msg: print(msg, end=""), level=LOG_LEVEL, colorize=True)

    count = simulate(
        num_players=SIM_NUM_PLAYERS,
        start_date=SIM_START_DATE,
        end_date=SIM_END_DATE,
        output_path=RAW_EVENTS_PATH,
    )
    logger.success(f"Simulation complete: {count:,} events written to {RAW_EVENTS_PATH}")


if __name__ == "__main__":
    main()
