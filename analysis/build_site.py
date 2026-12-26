"""Build docs/index.html (GitHub Pages) from the committed analysis CSVs.

The page template lives in analysis/site/template.html. This script fills its
%%TOKENS%% with numbers formatted from analysis/results/*.csv and embeds every
result and extract CSV as JSON for the in-page explorer. Only aggregates are
read; nothing here touches Databricks.
"""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read_dir(folder: Path) -> dict[str, list[dict]]:
    return {
        p.stem: list(csv.DictReader(p.open(newline="")))
        for p in sorted(folder.glob("*.csv"))
    }


def pct(x: str, digits: int = 1) -> str:
    return f"{100 * float(x):.{digits}f}%"


def pp(x: str, digits: int = 1) -> str:
    v = 100 * float(x)
    return f"{'−' if v < 0 else '+'}{abs(v):.{digits}f}"


def millions(x: str, digits: int = 1) -> str:
    return f"{int(x) / 1e6:.{digits}f}M"


def tokens(
    results: dict[str, list[dict]], extracts: dict[str, list[dict]]
) -> dict[str, str]:
    totals = {r["scope"]: r for r in results["q0_totals"]}["all"]
    study = {r["scope"]: r for r in results["q0_totals"]}["study"]
    profile = results["q0_data_profile"][0]
    overall = {r["metric"]: r for r in results["q1_overall_black_friday"]}
    tried = {(r["metric"], r["baseline"]): r for r in results["q3_baseline_choice"]}
    daily = {r["event_date"]: r for r in results["q0_anomaly_daily"]}
    no_cart = {
        r["event_date"]: r["share_buyers_without_cart"]
        for r in extracts["tracking_health_daily"]
    }
    broken = [float(share) for d, share in no_cart.items() if d < "2019-11-08"]
    cart, buy = overall["cart_rate"], overall["purchase_rate"]
    kept = overall["cart_to_purchase"]
    october = tried["purchase_rate", "october"]
    after = {
        r["period"]: r
        for r in results["q4_after_black_friday"]
        if r["metric"] == "cart_rate" and r["compared_with"] == "black_friday_week"
    }
    unseen = {
        r["rules"]: r
        for r in results["q5_monitoring_score"]
        if r["period"] == "dec_apr"
    }
    return {
        "EVENTS": millions(totals["events"]),
        "SESSIONS": millions(totals["sessions"]),
        "PURCHASES": millions(totals["purchases"], 2),
        "USERS": millions(totals["users"]),
        "STUDY_EVENTS": millions(study["events"]),
        "CART_DEC1": pct(after["dec_1_14"]["rate"]),
        "CART_DEC2": pct(after["dec_15_31"]["rate"]),
        "UNSEEN_FAULTY": unseen["frozen"]["faulty_days"],
        "UNSEEN_CAUGHT": unseen["frozen"]["caught"],
        "UNSEEN_HEALTHY": unseen["frozen"]["healthy_days"],
        "UNSEEN_FALSE_ALARMS": unseen["frozen"]["false_alarms"],
        "UNSEEN_CAUGHT_NOW": unseen["current"]["caught"],
        "CART_BASE": pct(cart["baseline_rate"]),
        "CART_BF": pct(cart["rate"]),
        "CART_DIFF": pp(cart["diff"], 2),
        "CART_LOW": pp(cart["ci_low"], 2),
        "CART_HIGH": pp(cart["ci_high"], 2),
        "BUY_BASE": pct(buy["baseline_rate"]),
        "BUY_BF": pct(buy["rate"]),
        "BUY_DIFF": pp(buy["diff"], 2),
        "BUY_LOW": pp(buy["ci_low"], 2),
        "BUY_HIGH": pp(buy["ci_high"], 2),
        "BUY_OCT": pct(october["baseline_rate"]),
        "KEPT_BASE": pct(kept["baseline_rate"]),
        "KEPT_BF": pct(kept["rate"]),
        "ALL_DAYS_CART_DIFF": pp(tried["cart_rate", "all_days_from_oct28"]["diff"]),
        "GAP_ONLY_CART_DIFF": pp(tried["cart_rate", "gap_removed_from_oct28"]["diff"]),
        "NO_CART_NOV7": pct(no_cart["2019-11-07"]),
        "NO_CART_NOV8": pct(no_cart["2019-11-08"]),
        "NO_CART_MIN": pct(min(broken), 0),
        "NO_CART_MAX": pct(max(broken), 0),
        "GAP_CARTS": f"{int(daily['2019-11-15']['carts']):,}",
        "GAP_PURCHASES_17": f"{int(daily['2019-11-17']['purchases']):,}",
        "SPAN_DAY": pct(profile["share_spanning_days"], 2),
        "SPAN_MAX": profile["max_span_days"],
        "MEDIAN_SECONDS": profile["median_seconds"],
    }


def build(results_dir: Path, extracts_dir: Path) -> str:
    results = read_dir(results_dir)
    extracts = read_dir(extracts_dir)
    html = (HERE / "site" / "template.html").read_text()
    for key, value in tokens(results, extracts).items():
        html = html.replace(f"%%{key}%%", value)
    # JSON inside <script>: escape '<' so data can never close the tag.
    data = json.dumps({"results": results, "extracts": extracts}, separators=(",", ":"))
    html = html.replace("%%DATA%%", data.replace("<", "\\u003c"))
    leftover = sorted(set(part.split("%%")[0] for part in html.split("%%")[1::2]))
    if leftover:
        raise ValueError(f"unfilled template tokens: {leftover}")
    return html


def main() -> None:
    out = ROOT / "docs" / "index.html"
    out.write_text(build(HERE / "results", HERE / "extracts"))
    print(f"{out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
