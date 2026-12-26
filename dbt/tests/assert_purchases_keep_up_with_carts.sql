-- Data-quality guard: plenty of carts but hardly any purchases almost certainly
-- means purchase tracking failed, not that nobody bought. An outage rarely
-- reaches exactly zero: Apr 20, 2020 has 113,881 carts and 22 purchases.
-- Severity warn: surface it on every build without blocking;
-- dim_date.tracking_status keeps known faults out of analyses.
{{ config(severity='warn') }}

select event_date, carts, purchases
from {{ ref('mart_tracking_health_daily') }}
where is_purchase_tracking_down
