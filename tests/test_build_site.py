import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))

import build_site  # noqa: E402

RESULTS = {
    "q0_totals": "scope,events,sessions,purchases,users,first_day,last_day\n"
    "all,410330324,89693594,6654000,15639803,2019-10-01,2020-04-30\n"
    "study,109820004,23016650,1659703,5316649,2019-10-01,2019-11-30\n",
    "q4_after_black_friday": "metric,period,compared_with,rate,baseline_rate,diff\n"
    "cart_rate,dec_1_14,black_friday_week,0.1170,0.1171,-0.0001\n"
    "cart_rate,dec_15_31,black_friday_week,0.1346,0.1171,0.0174\n",
    "q5_monitoring_score": "period,rules,faulty_days,caught,healthy_days,false_alarms\n"
    "dec_apr,frozen,20,5,132,0\ndec_apr,current,20,17,132,0\n",
    "q0_data_profile": "sessions,share_spanning_days,share_spanning_week,"
    "max_span_days,median_seconds\n23016650,0.00282,0.00035,60,61\n",
    "q1_overall_black_friday": "metric,rate,baseline_rate,diff,ci_low,ci_high\n"
    "cart_rate,0.1171,0.1029,0.0142,0.0055,0.0228\n"
    "purchase_rate,0.0560,0.0481,0.0079,0.0034,0.0125\n"
    "cart_to_purchase,0.4786,0.4675,0.0111,-0.0021,0.0243\n",
    "q3_baseline_choice": "metric,baseline,baseline_rate,diff\n"
    "cart_rate,all_days_from_oct28,0.1343,-0.0172\n"
    "cart_rate,gap_removed_from_oct28,0.0921,0.0250\n"
    "purchase_rate,october,0.0681,-0.0121\n",
    "q0_anomaly_daily": "event_date,events,views,carts,purchases\n"
    "2019-11-15,6205340,5737078,468262,0\n2019-11-17,6379921,5783122,411604,185195\n",
}
EXTRACTS = {
    "tracking_health_daily": "event_date,buying_sessions,share_buyers_without_cart\n"
    "2019-10-15,22397,0.415\n2019-11-07,21396,0.672\n2019-11-08,22092,0.009\n",
    "mart_funnel_daily": "session_date,category_l1,sessions,carted_sessions,"
    "purchased_sessions,cart_rate,purchase_rate,is_black_friday_week\n"
    "2019-11-29,</script><b>x,10,2,1,0.2,0.1,true\n",
    "abandonment_daily": "category_l1,price_band,cart_date,carted_items,abandoned_items\n"
    "electronics,4,2019-11-29,10,4\n",
}


def write(tmp_path):
    for folder, files in (("results", RESULTS), ("extracts", EXTRACTS)):
        (tmp_path / folder).mkdir()
        for name, text in files.items():
            (tmp_path / folder / f"{name}.csv").write_text(text)
    return tmp_path / "results", tmp_path / "extracts"


def test_build_renders_headline_and_what_each_baseline_would_have_said(tmp_path):
    html = build_site.build(*write(tmp_path))

    assert "10.3%" in html and "11.7%" in html and "+1.42 pp" in html
    assert "+0.55" in html and "+2.28" in html
    assert "−1.7 pp" in html and "+2.5 pp" in html  # both rejected baselines
    assert "6.8%" in html  # October's higher purchase rate is stated
    assert "67.2%" in html and "0.9%" in html
    assert "468,262" in html and "185,195" in html
    assert "410.3M" in html and "89.7M" in html and "6.65M" in html
    assert "109.8M" in html  # the study window is named separately
    assert "11.7% on Dec 1–14" in html and "13.5% on Dec 15–31" in html
    assert "caught 5 of 20 faulty days" in html


def test_build_embeds_all_csv_rows_as_json(tmp_path):
    html = build_site.build(*write(tmp_path))

    raw = re.search(
        r'<script id="data" type="application/json">(.*?)</script>', html, re.S
    ).group(1)
    data = json.loads(raw)
    assert data["extracts"]["mart_funnel_daily"][0]["category_l1"] == "</script><b>x"
    assert data["results"]["q0_totals"][1]["events"] == "109820004"


def test_build_escapes_script_breakouts_and_leaves_no_tokens(tmp_path):
    html = build_site.build(*write(tmp_path))

    assert "</script><b>x" not in html
    assert "%%" not in html
