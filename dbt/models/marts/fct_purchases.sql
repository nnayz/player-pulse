-- Fact table: one row per completed IAP purchase

SELECT
    event_id        AS purchase_id,
    player_id,
    session_id,
    offer_id,
    price_usd,
    currency,
    transaction_id,
    event_timestamp AS purchased_at,
    platform,
    country
FROM {{ ref('stg_events') }}
WHERE event_name = 'iap_completed'
  AND offer_id IS NOT NULL
  AND price_usd IS NOT NULL
  AND transaction_id IS NOT NULL
