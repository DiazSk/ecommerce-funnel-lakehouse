import sys
from pathlib import Path

import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))

import compare  # noqa: E402

A = [(50, 1000), (55, 1000), (47, 1000), (60, 1000)]
B = [(70, 1000), (82, 1000), (64, 1000)]


def test_difference_matches_welch_when_days_are_equally_large():
    got = compare.difference(B, A)

    rates = [[k / n for k, n in days] for days in (B, A)]
    ci = stats.ttest_ind(*rates, equal_var=False).confidence_interval(0.95)
    assert got["diff"] == pytest.approx(0.072 - 0.053)
    assert (got["ci_low"], got["ci_high"]) == pytest.approx((ci.low, ci.high))


def test_paired_difference_matches_paired_t_when_days_are_equally_large():
    first, second = A[:3], B
    got = compare.paired_difference(second, first)

    rates = [[k / n for k, n in days] for days in (second, first)]
    ci = stats.ttest_rel(*rates).confidence_interval(0.95)
    assert (got["ci_low"], got["ci_high"]) == pytest.approx((ci.low, ci.high))


def test_difference_is_centred_on_pooled_rates_not_the_mean_of_daily_rates():
    got = compare.difference([(10, 100), (900, 1000)], [(1, 10), (1, 10)])

    assert got["rate"] == pytest.approx(910 / 1100)


def test_a_day_with_no_units_is_ignored():
    assert compare.difference(B + [(0, 0)], A) == compare.difference(B, A)


def test_after_black_friday_compares_each_window_with_both_references():
    def days(prefix, first, last, hits):
        return {f"{prefix}-{d:02d}": (hits + d % 3, 1000) for d in range(first, last)}

    series = {
        **days("2019-11", 18, 25, 50),  # baseline
        **days("2019-11", 25, 31, 70),  # Black Friday week
        **days("2019-12", 1, 15, 70),
        **days("2019-12", 15, 32, 90),
    }
    rows = compare.after_black_friday(
        {"cart_rate": series}, base=lambda d: d < "2019-11-25"
    )

    got = {(r["period"], r["compared_with"]): r["diff"] for r in rows}
    assert got["dec_1_14", "baseline"] == pytest.approx(0.02, abs=0.001)
    assert got["dec_1_14", "black_friday_week"] == pytest.approx(0, abs=0.001)
    assert got["dec_15_31", "black_friday_week"] == pytest.approx(0.02, abs=0.001)


def test_monitoring_scores_frozen_and_current_rules_per_incident():
    def day(date, status, carts=5000, purchases=1000, cart_flag=False, now=False):
        return {
            "event_date": date,
            "tracking_status": status,
            "carts": str(carts),
            "purchases": str(purchases),
            "is_cart_tracking_incomplete": str(cart_flag).lower(),
            "is_purchase_tracking_down": str(now).lower(),
            "is_purchase_duplicated": "false",
        }

    calendar = [
        day("2019-10-01", "cart_events_missing", cart_flag=True),
        day("2019-10-02", "ok"),
        day("2020-01-01", "purchase_events_missing", purchases=20, now=True),
        day("2020-01-02", "purchase_events_missing", purchases=0, now=True),
        day("2020-01-03", "ok", cart_flag=True),
        day("2020-01-04", "purchase_events_missing"),
    ]

    incidents, scores = compare.monitoring(calendar)

    assert [(i["start"], i["end"], i["days"]) for i in incidents] == [
        ("2019-10-01", "2019-10-01", 1),
        ("2020-01-01", "2020-01-02", 2),
        ("2020-01-04", "2020-01-04", 1),
    ]
    assert [i["caught_by_frozen_rules"] for i in incidents] == [1, 1, 0]
    assert [i["caught_by_current_rules"] for i in incidents] == [1, 2, 0]
    unseen = {s["rules"]: s for s in scores if s["period"] == "dec_apr"}
    assert unseen["frozen"] == {
        "period": "dec_apr",
        "rules": "frozen",
        "faulty_days": 3,
        "caught": 1,
        "healthy_days": 1,
        "false_alarms": 1,
    }
    assert unseen["current"]["caught"] == 2
