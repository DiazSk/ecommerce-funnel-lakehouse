-- The incremental table must agree with the events it was built from: same
-- carted items, and the same number of them bought in the same session.
with from_events as (
    select user_session, product_id, max(case when event_type = 'purchase' then 1 else 0 end) as purchased
    from {{ ref('stg_events') }}
    where user_session is not null
    group by user_session, product_id
    having max(case when event_type = 'cart' then 1 else 0 end) = 1
)

select coalesce(c.user_session, e.user_session) as user_session
from {{ ref('fct_cart_items') }} c
full outer join from_events e
    on c.user_session = e.user_session
   and c.product_id = e.product_id
where c.user_session is null
   or e.user_session is null
   or c.purchased != e.purchased
