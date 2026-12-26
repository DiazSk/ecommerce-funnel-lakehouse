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
