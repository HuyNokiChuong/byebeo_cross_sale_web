# Event Tracking Spec

## Required events
- `impression`
- `click`
- `add_to_cart`
- `purchase`

## Required fields
- `event_id` (uuid)
- `event_time` (RFC3339)
- `event_type`
- `user.device_id`
- at least one of: `request_id`, `tracking_token`
- `sku_id`, `qty`, `price`

## Placement values
- `home`, `plp`, `pdp`, `cart`, `checkout`, `post_purchase`

## Attribution join keys
- Primary: `tracking_token`
- Secondary: `request_id`

## Data quality checks
- Deduplicate by `event_id`.
- Reject payloads missing both attribution keys.
- Validate `qty >= 1`, `price > 0`.
