-- One row per product carted in a session, dated by its first cart event.
-- purchased = the same session also bought that product.
{{ config(materialized='incremental', incremental_strategy='merge', unique_key=['user_session', 'product_id']) }}
{%- set month = load_month() %}

select
    user_session,
    product_id,
    min(case when event_type = 'cart' then event_date end) as cart_date,
    max(case when event_type = 'purchase' then 1 else 0 end) as purchased
from {{ ref('stg_events') }}
where user_session is not null
{% if is_incremental() and month is not none %}
  and user_session in (
    {{ sessions_in_load_month() }}
  )
{% endif %}
group by user_session, product_id
having max(case when event_type = 'cart' then 1 else 0 end) = 1
