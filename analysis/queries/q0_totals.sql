-- Q0b: headline scale figures: everything loaded, and the Black Friday study window.
select
    scope,
    count(*) as events,
    count(distinct user_session) as sessions,
    sum(case when event_type = 'purchase' then 1 else 0 end) as purchases,
    count(distinct user_id) as users,
    min(event_date) as first_day,
    max(event_date) as last_day
from workspace.rees46.raw_events
lateral view explode(
    case when event_date <= '2019-11-30' then array('all', 'study') else array('all') end
) as scope
group by scope
order by scope
