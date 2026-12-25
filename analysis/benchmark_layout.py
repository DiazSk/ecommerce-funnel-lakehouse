"""Is raw_events better partitioned by day, or liquid clustered?

Copies raw_events into a liquid clustered table, runs three queries the pipeline
really runs against both layouts, and writes the time and bytes each one read to
analysis/benchmarks/layout.csv. Drops the copy at the end.
"""

import json
import statistics
import time
import uuid

from run_queries import HERE, cli, warehouse_id, write_csv

PARTITIONED = "workspace.rees46.raw_events"
CLUSTERED = "workspace.rees46.raw_events_clustered"
REPEATS = 3
MONTH = "event_date >= '2020-02-01' and event_date < '2020-03-01'"
QUERIES = {
    # dim_products_monthly: one month of events, all product columns.
    "one_month_of_products": "select count(distinct product_id, category_id, brand), "
    f"max(price) from {{table}} where {MONTH}",
    # fct_sessions, incremental: every event of the sessions a month touched.
    "sessions_touched_by_a_month": "select count(*), max(events) from (select user_session, "
    "count(*) as events, min(event_time), max(event_time) from {table} "
    f"where user_session in (select user_session from {{table}} where {MONTH}) "
    "group by user_session)",
    # mart_tracking_health_daily: event mix of every day in the table.
    "daily_event_mix": "select sum(carts), sum(purchases) from (select event_date, "
    "count_if(event_type = 'cart') as carts, count_if(event_type = 'purchase') as purchases "
    "from {table} group by event_date)",
}


def execute(statement: str, wh: str) -> str:
    """Run a statement to the end and return its ID."""
    body = {"warehouse_id": wh, "statement": statement, "wait_timeout": "50s"}
    response = cli("api", "post", "/api/2.0/sql/statements", body=body)
    path = f"/api/2.0/sql/statements/{response['statement_id']}"
    while response["status"]["state"] in ("PENDING", "RUNNING"):
        time.sleep(3)
        response = cli("api", "get", path)
    if response["status"]["state"] != "SUCCEEDED":
        raise RuntimeError(json.dumps(response["status"]))
    return response["statement_id"]


def metrics(statement_id: str) -> dict:
    """Query-history metrics, which arrive shortly after the query ends."""
    path = (
        "/api/2.0/sql/history/queries?include_metrics=true"
        f"&filter_by.statement_ids={statement_id}"
    )
    for _ in range(20):
        found = cli("api", "get", path).get("res", [])
        if found and found[0].get("is_final"):
            return found[0]["metrics"]
        time.sleep(3)
    raise RuntimeError(f"no final metrics for {statement_id}")


def main() -> None:
    wh = warehouse_id()
    rows = []
    try:
        execute(
            f"create or replace table {CLUSTERED} cluster by (event_date, user_session) "
            f"as select * from {PARTITIONED}",
            wh,
        )
        execute(f"optimize {CLUSTERED}", wh)
        layouts = {"partitioned": PARTITIONED, "clustered": CLUSTERED}
        for name, sql in QUERIES.items():
            runs: dict[str, list[dict]] = {layout: [] for layout in layouts}
            # Alternate the layouts so warehouse warm-up favors neither.
            for _ in range(REPEATS):
                for layout, table in layouts.items():
                    # A unique literal keeps the result cache out of it.
                    statement = (
                        f"select '{uuid.uuid4()}', * from ({sql.format(table=table)})"
                    )
                    m = metrics(execute(statement, wh))
                    if m.get("result_from_cache"):
                        raise RuntimeError("answered from the result cache")
                    runs[layout].append(m)
            for layout, ms in runs.items():
                rows.append(
                    [
                        name,
                        layout,
                        round(statistics.median(m["execution_time_ms"] for m in ms)),
                        round(statistics.median(m["read_bytes"] for m in ms) / 1e6),
                        round(statistics.median(m["read_files_count"] for m in ms)),
                        " ".join(str(m["execution_time_ms"]) for m in ms),
                    ]
                )
    finally:
        execute(f"drop table if exists {CLUSTERED}", wh)
    header = ["query", "layout", "median_ms", "read_mb", "files_read", "runs_ms"]
    write_csv(HERE / "benchmarks" / "layout.csv", header, rows)


if __name__ == "__main__":
    main()
