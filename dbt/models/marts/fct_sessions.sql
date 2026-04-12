-- Fact table: one row per game session

WITH session_starts AS (
    SELECT
        session_id,
        player_id,
        event_timestamp AS session_start,
        platform,
        country,
        app_version
    FROM {{ ref('stg_events') }}
    WHERE event_name = 'session_start'
),

session_ends AS (
    SELECT
        session_id,
        event_timestamp     AS session_end,
        duration_seconds
    FROM {{ ref('stg_events') }}
    WHERE event_name = 'session_end'
),

level_stats AS (
    SELECT
        session_id,
        COUNT(CASE WHEN event_name = 'level_started'   THEN 1 END) AS levels_played,
        COUNT(CASE WHEN event_name = 'level_completed' THEN 1 END) AS levels_completed
    FROM {{ ref('stg_events') }}
    WHERE event_name IN ('level_started', 'level_completed')
    GROUP BY session_id
)

SELECT
    ss.session_id,
    ss.player_id,
    ss.session_start,
    se.session_end,
    COALESCE(se.duration_seconds, 0)        AS duration_seconds,
    COALESCE(ls.levels_played, 0)           AS levels_played,
    COALESCE(ls.levels_completed, 0)        AS levels_completed,
    ss.platform,
    ss.country,
    ss.app_version
FROM session_starts ss
LEFT JOIN session_ends  se USING (session_id)
LEFT JOIN level_stats   ls USING (session_id)
