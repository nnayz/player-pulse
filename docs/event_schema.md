# Event Schema Reference

All events share a common base payload plus event-specific fields.

## Base Fields

| Field | Type | Description |
|-------|------|-------------|
| `event_id` | UUID string | Unique event identifier |
| `player_id` | UUID string | Player identifier |
| `event_name` | string | Event type (see below) |
| `event_timestamp` | ISO 8601 string | UTC timestamp |
| `session_id` | UUID string | Session identifier |
| `app_version` | string | App version (e.g. `1.2.0`) |
| `platform` | enum | `ios`, `android`, `pc` |
| `country` | string | ISO 3166-1 alpha-2 country code |

## Event Types

### `player_registered`
Fired once on first registration.
- `acquisition_channel` — `organic_search` | `paid_social` | `referral` | `influencer` | `app_store_browse`
- `device` — device model string

### `session_start` / `session_end`
- `session_end.duration_seconds` — session length in seconds

### `level_started`
- `level_id` — integer
- `difficulty` — `easy` | `normal` | `hard` | `expert`

### `level_completed`
- `level_id`, `score`, `time_seconds`

### `level_failed`
- `level_id`, `reason` — `time_out` | `lives_depleted` | `quit` | `disconnect`

### `tutorial_step`
- `step_number` — 1–10
- `completed` — boolean

### `iap_initiated` / `iap_completed` / `iap_failed`
- `offer_id` — offer catalog ID
- `price_usd` — price in USD
- `iap_completed.transaction_id` — payment processor transaction ID
- `iap_failed.reason` — `payment_declined` | `network_error` | `cancelled` | `fraud_check`

### `ad_watched`
- `placement` — `interstitial` | `rewarded` | `banner` | `offerwall`
- `reward_type` — `coins` | `lives` | `boost` | `none`

### `friend_invited`
- `channel` — `whatsapp` | `sms` | `email` | `in_game` | `social`

### `player_churned`
Synthetic event generated when a player stops appearing in the simulation.

## Known Data Quality Issues (Intentional)

| Issue | Rate | Purpose |
|-------|------|---------|
| Missing required fields | ~0.5% | Tests validation detection |
| Malformed timestamps | ~0.2% | Tests timestamp parsing |
| Duplicate `event_id`s | ~0.1% | Tests deduplication |
| IAP blackout window | 6 hours on 2026-03-14 | Simulates tracking regression |
