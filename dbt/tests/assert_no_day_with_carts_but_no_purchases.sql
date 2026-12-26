-- Data-quality guard: a day with substantial cart activity but zero purchases
-- almost certainly means purchase tracking failed, not that nobody bought.
-- REES46 has one such day (2019-11-15). Severity warn: surface it on every
-- build without blocking; dim_date.tracking_status keeps it out of analyses.
{{ config(severity='warn') }}

select event_date, carts, purchases
from {{ ref('mart_tracking_health_daily') }}
where is_purchase_tracking_down
