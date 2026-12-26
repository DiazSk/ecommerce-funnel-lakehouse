-- Is the source still recording the whole funnel? Row counts can look normal
-- while one event type goes missing, so this watches the funnel's shape.
with events as (
    select
        event_date,
        count(*) as events,
        sum(case when event_type = 'cart' then 1 else 0 end) as carts,
        sum(case when event_type = 'purchase' then 1 else 0 end) as purchases
    from {{ ref('stg_events') }}
    group by event_date
),

buyers as (
    -- carts counts cart events only, unlike reached_cart, which a purchase
    -- alone also satisfies and which therefore hides missing cart events.
    select
        session_date,
        count(*) as buying_sessions,
        sum(case when carts = 0 then 1 else 0 end) as buying_sessions_without_cart
    from {{ ref('fct_sessions') }}
    where purchases > 0
    group by session_date
),

purchase_gaps as (
    select
        event_date,
        unix_timestamp(event_time) - unix_timestamp(lag(event_time) over (
            partition by user_session, product_id order by event_time
        )) as seconds_since_same_purchase
    from {{ ref('stg_events') }}
    where event_type = 'purchase'
),

repeats as (
    -- Logged twice, a moment apart: exact deduplication can't see these.
    select event_date, count(*) as repeated_purchases
    from purchase_gaps
    where seconds_since_same_purchase <= 5
    group by event_date
)

select
    e.event_date,
    e.events,
    e.carts,
    e.purchases,
    coalesce(b.buying_sessions, 0) as buying_sessions,
    coalesce(b.buying_sessions_without_cart, 0) as buying_sessions_without_cart,
    b.buying_sessions_without_cart / b.buying_sessions as share_buyers_without_cart,
    coalesce(r.repeated_purchases, 0) as repeated_purchases,
    -- Volume floors keep quiet days and small samples from raising a flag.
    e.carts >= {{ var('tracking_min_volume') }}
        and e.purchases < {{ var('min_purchases_per_cart') }} * e.carts as is_purchase_tracking_down,
    e.purchases >= {{ var('tracking_min_volume') }}
        and coalesce(r.repeated_purchases, 0) > {{ var('max_share_repeated_purchases') }} * e.purchases as is_purchase_duplicated,
    coalesce(
        b.buying_sessions >= {{ var('tracking_min_volume') }}
        and b.buying_sessions_without_cart / b.buying_sessions > {{ var('max_share_buyers_without_cart') }},
        false
    ) as is_cart_tracking_incomplete
from events e
left join buyers b
    on e.event_date = b.session_date
left join repeats r
    on e.event_date = r.event_date
