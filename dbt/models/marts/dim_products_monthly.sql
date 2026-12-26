-- One row per product and month, with the attributes it had at the end of it.
-- The store re-filed most of its catalog in December 2019 (iPhones moved from
-- electronics to construction.tools), so a "latest attributes" table would
-- rewrite the categories of every earlier month. Each month is built from its
-- own events only: loading a new month never changes an old one.
{{ config(materialized='incremental', incremental_strategy='merge', unique_key=['product_id', 'month_start']) }}
{%- set month = load_month() %}

with ranked as (
    select
        *,
        cast(date_trunc('MONTH', event_date) as date) as month_start,
        row_number() over (
            partition by product_id, date_trunc('MONTH', event_date)
            order by event_time desc, event_key
        ) as recency
    from {{ ref('stg_events') }}
    {% if is_incremental() and month is not none %}
    where event_date >= to_date('{{ month }}-01')
      and event_date < add_months(to_date('{{ month }}-01'), 1)
    {% endif %}
)

select
    product_id,
    month_start,
    category_id,
    category_code,
    category_l1,
    category_l2,
    brand,
    price,
    ntile(4) over (partition by month_start, category_l1 order by price, product_id) as price_band
from ranked
where recency = 1
