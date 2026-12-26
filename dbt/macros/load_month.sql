{# The month being loaded, or none for a full build. Rejects anything but YYYY-MM. #}
{% macro load_month() -%}
    {%- set month = var('load_month') -%}
    {%- if month is not none and not modules.re.fullmatch('[0-9]{4}-(0[1-9]|1[0-2])', month | string) -%}
        {{ exceptions.raise_compiler_error("load_month must be YYYY-MM, got '" ~ month ~ "'") }}
    {%- endif -%}
    {{ return(month) }}
{%- endmacro %}

{#
  Sessions with any event in the loaded month, whatever day they started.
  REES46 session IDs can span months (up to 211 days in the real data), so a
  date lookback would leave stale rows. Correct for any session length and any
  load order.
#}
{% macro sessions_in_load_month() -%}
    select user_session
    from {{ ref('stg_events') }}
    where event_date >= to_date('{{ load_month() }}-01')
      and event_date < add_months(to_date('{{ load_month() }}-01'), 1)
{%- endmacro %}
