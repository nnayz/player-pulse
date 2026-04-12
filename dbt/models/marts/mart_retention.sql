-- Retention mart: pre-computes D0/D1/D7/D14/D30 retention per player cohort

WITH player_dates AS (
    SELECT
        player_id,
        registered_at::DATE                      AS reg_date,
        DATE_TRUNC('month', registered_at)::DATE AS cohort_month
    FROM {{ ref('dim_players') }}
),

active_dates AS (
    SELECT DISTINCT
        player_id,
        session_start::DATE AS active_date
    FROM {{ ref('fct_sessions') }}
),

joined AS (
    SELECT
        pd.player_id,
        pd.reg_date          AS cohort_date,
        pd.cohort_month,
        ad.active_date,
        DATEDIFF('day', pd.reg_date, ad.active_date) AS day_number
    FROM player_dates pd
    JOIN active_dates ad USING (player_id)
    WHERE ad.active_date >= pd.reg_date
),

cohort_sizes AS (
    SELECT
        cohort_date,
        cohort_month,
        COUNT(DISTINCT player_id) AS cohort_size
    FROM joined
    WHERE day_number = 0
    GROUP BY cohort_date, cohort_month
),

retained AS (
    SELECT
        cohort_date,
        cohort_month,
        day_number,
        COUNT(DISTINCT player_id) AS retained_players
    FROM joined
    WHERE day_number IN (0, 1, 7, 14, 30)
    GROUP BY cohort_date, cohort_month, day_number
)

SELECT
    cs.cohort_date,
    cs.cohort_month,
    r.day_number,
    r.retained_players,
    cs.cohort_size,
    ROUND(r.retained_players * 100.0 / NULLIF(cs.cohort_size, 0), 4) AS retention_rate
FROM retained r
JOIN cohort_sizes cs USING (cohort_date, cohort_month)
