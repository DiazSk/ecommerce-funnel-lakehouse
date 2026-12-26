"""Compare Black Friday week with its baseline, from the committed daily extracts.

Reads analysis/extracts/*.csv and writes analysis/results/q1_* to q5_*.
Needs no Databricks account.

Every interval treats the day, not the session, as the independent unit.
Sessions on one day share its traffic, promotions and tracking faults, so
treating millions of them as independent gives intervals far too narrow.
"""

import csv
import math
from collections import defaultdict
from itertools import groupby
from pathlib import Path

from scipy import stats

HERE = Path(__file__).resolve().parent
MIN_N = 1000  # smallest group compared
OLD_START, OLD_END = "2019-10-28", "2019-11-24"  # the first published baseline

# December in two halves: did the change outlast Black Friday week?
AFTER = {
    "dec_1_14": ("2019-12-01", "2019-12-14"),
    "dec_15_31": ("2019-12-15", "2019-12-31"),
}
BLACK_FRIDAY = ("2019-11-25", "2019-11-30")

Days = list[tuple[int, int]]  # one (hits, units) pair per day


def pooled(days: Days) -> tuple[float, list[float]]:
    """Pooled rate, and each day's contribution to its error (linearized)."""
    total = sum(n for _, n in days)
    rate = sum(k for k, _ in days) / total
    return rate, [(k - rate * n) / total for k, n in days]


def variance(errors: list[float]) -> float:
    d = len(errors)
    return d / (d - 1) * sum(e * e for e in errors)


def interval(rate: float, base: float, var: float, df: float) -> dict[str, float]:
    margin = stats.t.ppf(0.975, df) * math.sqrt(var)
    diff = rate - base
    return {
        "rate": rate,
        "baseline_rate": base,
        "diff": diff,
        "ci_low": diff - margin,
        "ci_high": diff + margin,
    }


def difference(days: Days, base_days: Days) -> dict[str, float]:
    """Difference of two pooled rates over separate sets of days (Welch)."""
    days = [d for d in days if d[1]]
    base_days = [d for d in base_days if d[1]]
    (p1, e1), (p0, e0) = pooled(days), pooled(base_days)
    v1, v0 = variance(e1), variance(e0)
    df = (v1 + v0) ** 2 / (v1**2 / (len(e1) - 1) + v0**2 / (len(e0) - 1))
    return interval(p1, p0, v1 + v0, df)


def paired_difference(days: Days, base_days: Days) -> dict[str, float]:
    """Difference of two pooled rates measured on the same days, in order."""
    (p1, e1), (p0, e0) = pooled(days), pooled(base_days)
    errors = [a - b for a, b in zip(e1, e0, strict=True)]
    return interval(p1, p0, variance(errors), len(errors) - 1)


def read(extracts: Path, name: str) -> list[dict]:
    with (extracts / f"{name}.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def daily(rows: list[dict], date: str, hits: str, units: str) -> dict[str, tuple]:
    """Sum rows to one (hits, units) pair per day."""
    out: dict[str, tuple] = defaultdict(lambda: (0, 0))
    for r in rows:
        k, n = out[r[date]]
        out[r[date]] = (k + int(r[hits]), n + int(r[units]))
    return dict(sorted(out.items()))


def after_black_friday(metrics: dict[str, dict], base) -> list[dict]:
    """Each half of December against the baseline and against Black Friday week."""

    def between(window):
        return lambda d: window[0] <= d <= window[1]

    references = {"baseline": base, "black_friday_week": between(BLACK_FRIDAY)}
    rows = []
    for metric, series in metrics.items():
        for period, window in AFTER.items():
            days = [v for d, v in series.items() if between(window)(d)]
            for name, keep in references.items():
                ref = [v for d, v in series.items() if keep(d)]
                rows.append(
                    {
                        "metric": metric,
                        "period": period,
                        "compared_with": name,
                        **difference(days, ref),
                        "n": sum(n for _, n in days),
                        "baseline_n": sum(n for _, n in ref),
                    }
                )
    return rows


def monitoring(calendar: list[dict]) -> tuple[list[dict], list[dict]]:
    """How many faulty days the tracking checks catch, per incident and overall.

    The frozen rules are the two set on Oct-Nov, before any later month was
    loaded, so Dec-Apr is a fair test of them. The current rules were adjusted
    after seeing Dec-Apr, so their score there is not.
    """

    def true(row, column):
        return row[column] == "true"

    def frozen(r):
        no_purchases = int(r["carts"]) >= 1000 and int(r["purchases"]) == 0
        return true(r, "is_cart_tracking_incomplete") or no_purchases

    def current(r):
        return (
            true(r, "is_cart_tracking_incomplete")
            or true(r, "is_purchase_tracking_down")
            or true(r, "is_purchase_duplicated")
        )

    incidents: list[dict] = []
    for status, group in groupby(calendar, key=lambda r: r["tracking_status"]):
        days = list(group)
        if status != "ok":
            incidents.append(
                {
                    "start": days[0]["event_date"],
                    "end": days[-1]["event_date"],
                    "fault": status,
                    "days": len(days),
                    "caught_by_frozen_rules": sum(map(frozen, days)),
                    "caught_by_current_rules": sum(map(current, days)),
                }
            )
    scores = []
    for period, first, last in (
        ("oct_nov", "2019-10-01", "2019-11-30"),
        ("dec_apr", "2019-12-01", "2020-04-30"),
    ):
        days = [r for r in calendar if first <= r["event_date"] <= last]
        faulty = [r for r in days if r["tracking_status"] != "ok"]
        healthy = [r for r in days if r["tracking_status"] == "ok"]
        for name, rule in (("frozen", frozen), ("current", current)):
            scores.append(
                {
                    "period": period,
                    "rules": name,
                    "faulty_days": len(faulty),
                    "caught": sum(map(rule, faulty)),
                    "healthy_days": len(healthy),
                    "false_alarms": sum(map(rule, healthy)),
                }
            )
    return incidents, scores


def results(extracts: Path) -> dict[str, list[dict]]:
    calendar = {r["event_date"]: r for r in read(extracts, "tracking_health_daily")}
    period = {d: r["analysis_period"] for d, r in calendar.items()}
    status = {d: r["tracking_status"] for d, r in calendar.items()}
    sessions = read(extracts, "sessions_daily")
    funnel = read(extracts, "mart_funnel_daily")
    items = read(extracts, "abandonment_daily")

    def pick(series: dict, keep) -> Days:
        return [v for d, v in series.items() if keep(d)]

    def bf(d):
        return period[d] == "black_friday_week"

    def base(d):
        return period[d] == "baseline"

    def sized(row: dict, days: Days, base_days: Days) -> dict:
        n1, n0 = sum(n for _, n in days), sum(n for _, n in base_days)
        return {**row, "n": n1, "baseline_n": n0}

    metrics = {
        "cart_rate": daily(sessions, "session_date", "carted_sessions", "sessions"),
        "purchase_rate": daily(
            sessions, "session_date", "purchased_sessions", "sessions"
        ),
        "cart_to_purchase": daily(
            sessions, "session_date", "purchased_sessions", "carted_sessions"
        ),
        "cart_abandonment": daily(
            items, "cart_date", "abandoned_items", "carted_items"
        ),
    }

    # The baselines tried: what was published first, and why it changed.
    baselines = {
        "all_days_from_oct28": lambda d: OLD_START <= d <= OLD_END,
        "gap_removed_from_oct28": lambda d: OLD_START <= d <= OLD_END
        and status[d] != "purchase_events_displaced",
        "both_faults_removed": base,
        "week_before_only": lambda d: base(d) and d >= "2019-11-18",
    }

    def compare(series: dict, keep) -> dict:
        a, b = pick(series, bf), pick(series, keep)
        return sized(difference(a, b), a, b)

    q1 = [{"metric": m, **compare(s, base)} for m, s in metrics.items()]
    q3 = [
        {"metric": m, "baseline": name, **compare(s, keep)}
        for m, s in metrics.items()
        for name, keep in baselines.items()
    ]
    # Purchase events were logged normally in October, so October is a fair
    # baseline for purchases (not for anything that counts carts).
    october = {"metric": "purchase_rate", "baseline": "october"}
    q3.append(
        {**october, **compare(metrics["purchase_rate"], lambda d: d < "2019-11-01")}
    )

    by_category = []
    for cat in sorted({r["category_l1"] for r in funnel}):
        rows = [r for r in funnel if r["category_l1"] == cat]
        s = daily(rows, "session_date", "purchased_sessions", "sessions")
        if min(sum(n for _, n in pick(s, f)) for f in (bf, base)) >= MIN_N:
            by_category.append({"category_l1": cat, **compare(s, base)})

    bands, contrasts = [], []
    for cat in sorted({r["category_l1"] for r in items}):
        series = {}
        for band in "1234":
            rows = [
                r
                for r in items
                if r["category_l1"] == cat
                and r["price_band"] == band
                and status[r["cart_date"]] == "ok"
            ]
            s = series[band] = daily(
                rows, "cart_date", "abandoned_items", "carted_items"
            )
            k, n = (sum(v[i] for v in s.values()) for i in (0, 1))
            if n:
                bands.append(
                    {
                        "category_l1": cat,
                        "price_band": band,
                        "carted_items": n,
                        "abandoned_items": k,
                        "abandonment_rate": k / n,
                    }
                )
        days = sorted(series["1"].keys() | series["4"].keys())
        top, bottom = ([series[b].get(d, (0, 0)) for d in days] for b in "41")
        if min(sum(n for _, n in top), sum(n for _, n in bottom)) >= MIN_N:
            row = sized(paired_difference(top, bottom), top, bottom)
            contrasts.append({"category_l1": cat, **row})

    incidents, scores = monitoring(list(calendar.values()))
    return {
        "q1_overall_black_friday": q1,
        "q1_category_black_friday": sorted(by_category, key=lambda r: -r["diff"]),
        "q2_abandonment_by_band": bands,
        "q2_band_contrast": sorted(contrasts, key=lambda r: -r["diff"]),
        "q3_baseline_choice": q3,
        "q4_after_black_friday": after_black_friday(
            {m: s for m, s in metrics.items() if m != "cart_abandonment"}, base
        ),
        "q5_tracking_incidents": incidents,
        "q5_monitoring_score": scores,
    }


def main() -> None:
    for name, rows in results(HERE / "extracts").items():
        path = HERE / "results" / f"{name}.csv"
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        k: f"{v:.6f}" if isinstance(v, float) else v
                        for k, v in row.items()
                    }
                )
        print(f"analysis/results/{name}.csv: {len(rows)} rows")


if __name__ == "__main__":
    main()
