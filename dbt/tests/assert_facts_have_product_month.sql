-- Every carted or purchased product has attributes for the month it happened in,
-- so point-in-time joins never drop a row.
with used as (
    select product_id, cart_date as event_date from {{ ref('fct_cart_items') }}
    union all
    select product_id, event_date from {{ ref('fct_purchases') }}
)

select distinct u.product_id, date_trunc('MONTH', u.event_date) as month_start
from used u
left join {{ ref('dim_products_monthly') }} p
    on u.product_id = p.product_id
   and date_trunc('MONTH', u.event_date) = p.month_start
where p.product_id is null
