-- Q0d: did cart logging change on Nov 8? Per day, the share of buying sessions
-- that have no cart event at all. It uses event counts only, not the funnel rule
-- (where a purchase alone counts as reaching the cart and hides the problem).
select
    session_date,
    count(*) as buying_sessions,
    avg(case when carts = 0 then 1.0 else 0.0 end) as share_without_cart
from workspace.rees46_dbt.fct_sessions
where purchases > 0
group by session_date
order by session_date
