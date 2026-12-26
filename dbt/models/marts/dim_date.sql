with days as (
    select explode(sequence(
        to_date('{{ var("data_start") }}'),
        to_date('{{ var("data_end") }}'),
        interval 1 day
    )) as date_day
),

tracked as (
    select
        date_day,
        case
            {%- for fault in var('tracking_faults') %}
            when date_day between to_date('{{ fault.start }}') and to_date('{{ fault.end }}') then '{{ fault.status }}'
            {%- endfor %}
            else 'ok'
        end as tracking_status,
        date_day between to_date('{{ var("black_friday_week_start") }}')
            and to_date('{{ var("black_friday_week_end") }}') as is_black_friday_week
    from days
)

select
    date_day,
    year(date_day) as year,
    month(date_day) as month,
    dayofweek(date_day) as day_of_week,
    cast(date_trunc('WEEK', date_day) as date) as week_start,
    dayofweek(date_day) in (1, 7) as is_weekend,
    is_black_friday_week,
    tracking_status,
    -- The only two windows the analysis compares: both fully tracked.
    case
        when tracking_status != 'ok' then null
        when is_black_friday_week then 'black_friday_week'
        when date_day between to_date('{{ var("baseline_start") }}')
            and to_date('{{ var("baseline_end") }}') then 'baseline'
    end as analysis_period
from tracked
