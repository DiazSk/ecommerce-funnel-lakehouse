-- Data-quality guard: when many sessions buy without any cart event, the source
-- is dropping cart events. Cart metrics from those days can't be compared with
-- days that log carts fully. Severity warn, as for the purchase guard.
{{ config(severity='warn') }}

select event_date, buying_sessions, buying_sessions_without_cart, share_buyers_without_cart
from {{ ref('mart_tracking_health_daily') }}
where is_cart_tracking_incomplete
