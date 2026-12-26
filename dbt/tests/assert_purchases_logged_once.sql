-- Data-quality guard: the same session buying the same product again within
-- seconds, thousands of times a day, means the source logged purchases twice.
-- Purchase counts from those days are inflated; whether a session bought is not.
{{ config(severity='warn') }}

select event_date, purchases, repeated_purchases
from {{ ref('mart_tracking_health_daily') }}
where is_purchase_duplicated
