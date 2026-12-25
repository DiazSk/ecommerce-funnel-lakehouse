with carted as (
    select
        p.category_l1,
        p.price_band,
        cast(date_trunc('WEEK', c.cart_date) as date) as week_start,
        c.purchased
    from {{ ref('fct_cart_items') }} c
    join {{ ref('dim_products') }} p
        on c.product_id = p.product_id
)

select
    category_l1,
    price_band,
    week_start,
    count(*) as carted_items,
    sum(purchased) as purchased_items,
    sum(1 - purchased) as abandoned_items,
    sum(1 - purchased) / count(*) as abandonment_rate,
    week_start = cast(date_trunc('WEEK', to_date('{{ var("black_friday_week_start") }}')) as date) as is_black_friday_week
from carted
group by category_l1, price_band, week_start
