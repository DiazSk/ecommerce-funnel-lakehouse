"""Pull daily aggregates from the Databricks SQL warehouse into CSVs.

Uses the Databricks CLI's existing login (`databricks auth login`); prints
no credentials. Every file in analysis/queries/ becomes
analysis/results/<name>.csv, and each entry in EXTRACTS becomes
analysis/extracts/<name>.csv. Only aggregates are written. compare.py turns the
extracts into the published comparisons.
"""

import argparse
import csv
import json
import subprocess
import time
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
WAREHOUSE_NAME = "Serverless Starter Warehouse"
# The category and price extracts cover the Black Friday study (Oct-Nov 2019);
# sessions and tracking health cover every month.
STUDY_END = "2019-11-30"
EXTRACTS = {
    "mart_funnel_daily": "select * from workspace.rees46_dbt.mart_funnel_daily "
    f"where session_date <= '{STUDY_END}' order by session_date, category_l1",
    # Session grain (mart_funnel_daily is session x category), for the
    # dashboard's all-categories funnel so it matches q1_overall exactly.
    "sessions_daily": "select session_date, count(*) as sessions, "
    "sum(cast(reached_cart as int)) as carted_sessions, "
    "sum(cast(reached_purchase as int)) as purchased_sessions "
    "from workspace.rees46_dbt.fct_sessions "
    "group by session_date order by session_date",
    # Daily grain, so any window can be chosen after the fact.
    "abandonment_daily": "select p.category_l1, p.price_band, c.cart_date, "
    "count(*) as carted_items, sum(1 - c.purchased) as abandoned_items "
    "from workspace.rees46_dbt.fct_cart_items c "
    "join workspace.rees46_dbt.dim_products_monthly p on c.product_id = p.product_id "
    "and date_trunc('MONTH', c.cart_date) = p.month_start "
    f"where c.cart_date <= '{STUDY_END}' "
    "group by p.category_l1, p.price_band, c.cart_date "
    "order by c.cart_date, p.category_l1, p.price_band",
    # Source health per day, with the tracking status and analysis window of each.
    "tracking_health_daily": "select h.*, d.tracking_status, d.analysis_period "
    "from workspace.rees46_dbt.mart_tracking_health_daily h "
    "join workspace.rees46_dbt.dim_date d on h.event_date = d.date_day "
    "order by h.event_date",
}


def cli(*args: str, body: dict | None = None) -> dict:
    cmd = ["databricks", *args, "--output", "json"]
    if body is not None:
        cmd += ["--json", json.dumps(body)]
    return json.loads(
        subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    )


def warehouse_id() -> str:
    for w in cli("warehouses", "list"):
        if w["name"] == WAREHOUSE_NAME:
            return w["id"]
    raise RuntimeError(f"warehouse {WAREHOUSE_NAME!r} not found")


def result_rows(
    response: dict, fetch_chunk: Callable[[str], dict]
) -> tuple[list[str], list[list[str]]]:
    """Header and all rows of a finished statement, following every chunk."""
    state = response["status"]["state"]
    if state != "SUCCEEDED":
        message = response["status"].get("error", {}).get("message", "")
        raise RuntimeError(f"statement {state}: {message}")
    header = [c["name"] for c in response["manifest"]["schema"]["columns"]]
    chunk = response.get("result") or {}
    rows = list(chunk.get("data_array") or [])
    while chunk.get("next_chunk_internal_link"):
        chunk = fetch_chunk(chunk["next_chunk_internal_link"])
        rows += chunk.get("data_array") or []
    return header, rows


def run(statement: str, wh: str) -> tuple[list[str], list[list[str]]]:
    body = {"warehouse_id": wh, "statement": statement, "wait_timeout": "50s"}
    response = cli("api", "post", "/api/2.0/sql/statements", body=body)
    while response["status"]["state"] in ("PENDING", "RUNNING"):
        time.sleep(5)
        response = cli(
            "api", "get", f"/api/2.0/sql/statements/{response['statement_id']}"
        )
    return result_rows(response, lambda link: cli("api", "get", link))


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"{path.relative_to(HERE.parent)}: {len(rows)} rows")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="run a single query or extract by name")
    args = parser.parse_args(argv)
    wh = warehouse_id()
    jobs = {
        p.stem: (p.read_text(), HERE / "results" / f"{p.stem}.csv")
        for p in sorted((HERE / "queries").glob("*.sql"))
    }
    jobs |= {
        name: (sql, HERE / "extracts" / f"{name}.csv") for name, sql in EXTRACTS.items()
    }
    for name, (sql, out) in jobs.items():
        if args.only in (None, name):
            write_csv(out, *run(sql, wh))


if __name__ == "__main__":
    main()
