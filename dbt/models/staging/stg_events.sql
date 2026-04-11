-- Staging model: clean and type-cast raw events
-- Filters out rows with missing required fields and malformed timestamps

WITH source AS (
    SELECT *
    FROM raw.events
    WHERE
        event_id IS NOT NULL AND event_id != ''
        AND player_id IS NOT NULL AND player_id != ''
        AND event_name IS NOT NULL AND event_name != ''
        AND TRY_CAST(event_timestamp AS TIMESTAMPTZ) IS NOT NULL
),

deduplicated AS (
    SELECT *
    FROM (
        SELECT
            *,
            ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY _ingested_at) AS rn
        FROM source
    ) t
    WHERE rn = 1
)

SELECT
    event_id,
    player_id,
    event_name,
    TRY_CAST(event_timestamp AS TIMESTAMPTZ)   AS event_timestamp,
    session_id,
    app_version,
    LOWER(platform)                             AS platform,
    UPPER(country)                              AS country,
    -- extract event-specific fields from extra JSON
    json_extract_string(extra, '$.acquisition_channel')  AS acquisition_channel,
    json_extract_string(extra, '$.device')               AS device,
    TRY_CAST(json_extract_string(extra, '$.duration_seconds') AS INTEGER) AS duration_seconds,
    TRY_CAST(json_extract_string(extra, '$.level_id') AS INTEGER)         AS level_id,
    TRY_CAST(json_extract_string(extra, '$.score') AS INTEGER)            AS score,
    TRY_CAST(json_extract_string(extra, '$.time_seconds') AS INTEGER)     AS time_seconds,
    json_extract_string(extra, '$.reason')               AS reason,
    TRY_CAST(json_extract_string(extra, '$.step_number') AS INTEGER)      AS step_number,
    json_extract_string(extra, '$.completed')            AS tutorial_completed,
    json_extract_string(extra, '$.offer_id')             AS offer_id,
    TRY_CAST(json_extract_string(extra, '$.price_usd') AS DOUBLE)         AS price_usd,
    json_extract_string(extra, '$.currency')             AS currency,
    json_extract_string(extra, '$.transaction_id')       AS transaction_id,
    json_extract_string(extra, '$.placement')            AS ad_placement,
    json_extract_string(extra, '$.reward_type')          AS ad_reward_type,
    json_extract_string(extra, '$.channel')              AS invite_channel,
    _ingested_at
FROM deduplicated
