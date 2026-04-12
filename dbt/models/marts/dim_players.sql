-- Dimension table: one row per player with profile and lifetime stats

WITH registrations AS (
    SELECT
        player_id,
        MIN(event_timestamp)        AS registered_at,
        MAX(acquisition_channel)    AS acquisition_channel,
        MAX(platform)               AS platform,
        MAX(country)                AS country,
        MAX(device)                 AS device
    FROM {{ ref('stg_events') }}
    WHERE event_name = 'player_registered'
    GROUP BY player_id
),

sessions AS (
    SELECT
        player_id,
        COUNT(DISTINCT session_id) AS total_sessions
    FROM {{ ref('stg_events') }}
    WHERE event_name = 'session_start'
    GROUP BY player_id
),

purchases AS (
    SELECT
        player_id,
        SUM(price_usd)              AS total_spent,
        COUNT(*)                    AS purchase_count
    FROM {{ ref('stg_events') }}
    WHERE event_name = 'iap_completed'
    GROUP BY player_id
),

churn AS (
    SELECT DISTINCT player_id
    FROM {{ ref('stg_events') }}
    WHERE event_name = 'player_churned'
)

SELECT
    r.player_id,
    r.registered_at,
    r.acquisition_channel,
    r.platform,
    r.country,
    r.device,
    COALESCE(s.total_sessions, 0)   AS total_sessions,
    COALESCE(p.total_spent, 0)      AS total_spent,
    COALESCE(p.purchase_count, 0)   AS purchase_count,
    p.total_spent IS NOT NULL       AS is_paying,
    c.player_id IS NOT NULL         AS is_churned,
    -- persona assignment based on spend and sessions
    CASE
        WHEN COALESCE(p.total_spent, 0) >= 50  THEN 'whale'
        WHEN COALESCE(p.total_spent, 0) >= 15  THEN 'dolphin'
        WHEN COALESCE(p.total_spent, 0) > 0    THEN 'minnow'
        WHEN COALESCE(s.total_sessions, 0) >= 30 THEN 'f2p_engaged'
        WHEN c.player_id IS NOT NULL            THEN 'churner'
        ELSE 'f2p_casual'
    END AS persona
FROM registrations r
LEFT JOIN sessions   s USING (player_id)
LEFT JOIN purchases  p USING (player_id)
LEFT JOIN churn      c USING (player_id)
