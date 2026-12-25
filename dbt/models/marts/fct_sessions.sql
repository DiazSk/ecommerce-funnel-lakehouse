-- depends_on: {{ ref('stg_events') }}
{{ config(materialized='incremental', incremental_strategy='merge', unique_key='user_session') }}
{%- set month = load_month() %}

select *
from {{ ref('int_sessions') }}
{% if is_incremental() and month is not none %}
where user_session in (
    {{ sessions_in_load_month() }}
)
{% endif %}
