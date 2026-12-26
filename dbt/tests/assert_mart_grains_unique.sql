select 'funnel' as mart, cast(session_date as string) as d, category_l1, count(*) as n
from {{ ref('mart_funnel_daily') }}
group by session_date, category_l1
having count(*) > 1
union all
select 'abandonment', concat(price_band, '|', week_start), category_l1, count(*)
from {{ ref('mart_cart_abandonment') }}
group by category_l1, price_band, week_start
having count(*) > 1
union all
select 'cart_items', user_session, cast(product_id as string), count(*)
from {{ ref('fct_cart_items') }}
group by user_session, product_id
having count(*) > 1
union all
select 'products_monthly', cast(product_id as string), cast(month_start as string), count(*)
from {{ ref('dim_products_monthly') }}
group by product_id, month_start
having count(*) > 1
