# Did Black Friday change how shoppers buy? Only after fixing the tracking

*REES46 multi-category store, Oct–Nov 2019 · 109.8M events · 23.0M sessions · 1.66M purchases · 5.3M shoppers*

Interactive version: [the dashboard](https://diazsk.github.io/ecommerce-funnel-lakehouse/). It can put the faulty days back in.

## TL;DR
- **The source changed how it logs carts on Nov 8.** On Nov 7, 67.2% of buying sessions had no cart event. On Nov 8 it was 0.9%. Cart numbers from before and after that date can't be compared.
- **Black Friday week sent more shoppers to the cart.** On fully tracked days, 11.7% of sessions reached the cart, compared with 10.3% before: **+1.42 pp** (95% CI +0.55 to +2.28).
- **Once in the cart, they bought about as often as before:** 47.9% vs 46.7% (+1.11 pp, CI −0.21 to +2.43).
- **Purchase rate beat the weeks just before, not October.** It was 5.60%, compared with 4.81% on Nov 8–24 (+0.79 pp, CI +0.34 to +1.25), but October averaged 6.81%.
- **Pricier items are usually abandoned less, not more.** The priciest quarter of products is abandoned less than the cheapest in 5 of 7 categories (electronics −15.6 pp, CI −16.4 to −14.7). Appliances are the exception (+2.6 pp).

> **Correction.** The first version of this memo reported cart reach **+2.50 pp** and purchase rate **+0.36 pp**. Its baseline, Oct 28 – Nov 24, crossed the Nov 8 change, so 11 of its 24 days were missing most cart events. Its confidence intervals (±0.04 pp) also treated every session as independent, which made them roughly 20 times too narrow. [Section 1](#1-two-tracking-faults) shows how each version was built.

## 1. Two tracking faults

![Buying sessions with no cart event, per day](charts/q0_cart_tracking.png)

A shopper normally has to add an item to the cart before buying it, so nearly every buying session should have a cart event. That makes the share without one a direct check on cart logging.

| Days | Buying sessions with no cart event | Usable for |
|---|---|---|
| Oct 1 – Nov 7 | 42% to 69%, shifting in blocks of days | purchases only |
| Nov 8 – 13, Nov 18 – 30 | about 1% (3.6% on Black Friday) | everything |
| Nov 14 – 17 | carts logged, purchases missing or late | nothing |

**Fault 1: missing cart events, until Nov 7.** The share moves in steps that start and end at day boundaries, and it falls from 67.2% to 0.9% overnight. Cart events quadrupled that day (18,908 to 74,953) while total events rose 5%. Shoppers don't change like that; logging does.

**Fault 2: displaced purchases, Nov 14–17.** Nov 15 recorded 468,262 carts and no purchases. Nov 17 then recorded 185,195 purchases, about eight times a normal day, which looks like a backlog being written late.

What each baseline would have said about Black Friday week:

| Baseline | Cart reach | Purchase rate |
|---|---|---|
| Every day, Oct 28 – Nov 24 | −1.72 pp (−5.68 to +2.25) | −0.08 pp (−1.90 to +1.75) |
| Nov 14–17 removed (first published version) | +2.50 pp (+1.54 to +3.46) | +0.36 pp (−0.12 to +0.83) |
| **Both faults removed: Nov 8–24** | **+1.42 pp (+0.55 to +2.28)** | **+0.79 pp (+0.34 to +1.25)** |
| One week before only: Nov 18–24 | +1.33 pp (+0.45 to +2.22) | +0.60 pp (+0.13 to +1.06) |

The second row is the dangerous one. Its interval excludes zero, it points the right way, and it is still wrong, because a confidence interval can't detect a broken input.

*Source: `extracts/tracking_health_daily.csv`, `results/q3_baseline_choice.csv`, `queries/q0_anomaly_daily.sql`*

## 2. The funnel in Black Friday week
The baseline is Nov 8–24 without Nov 14–17 (13 days). Black Friday week is Nov 25–30 (6 days).

| | Baseline | Black Friday week | Difference (95% CI) |
|---|---|---|---|
| Sessions that reached the cart | 10.29% | 11.71% | +1.42 pp (+0.55 to +2.28) |
| Sessions that bought | 4.81% | 5.60% | +0.79 pp (+0.34 to +1.25) |
| Cart sessions that bought | 46.75% | 47.86% | +1.11 pp (−0.21 to +2.43) |
| Carted items abandoned | 55.42% | 54.34% | −1.09 pp (−2.17 to −0.00) |
| Sessions | 5,560,961 | 2,390,542 | |

Cart reach and purchase rate rose by similar proportions (14% and 16%), and the step from cart to purchase didn't clearly move. The small drop in abandonment is borderline, and it disappears against the week before alone (+0.16 pp, CI −0.58 to +0.90). The week's gain came from getting more shoppers to the cart.

**The purchase lift depends on the baseline.** Purchase events were logged normally in October, when 6.81% of sessions bought. Purchase rate then slid through early November as traffic grew. Black Friday week recovered part of that and was still 1.21 pp below October (CI −1.66 to −0.75). Calling it a lift is fair against the weeks just before, not against the autumn as a whole.

![Purchase rate change by category](charts/q1_purchase_rate_black_friday.png)

Purchase rate rose in 8 of 13 categories, led by electronics (+0.90 pp, CI +0.43 to +1.36), appliances (+0.71) and computers (+0.70). The other five show no detectable change: auto, apparel, sport, and two small ones, medicine and stationery. "Unknown" means products with no category code.

*Source: `results/q1_overall_black_friday.csv`, `results/q1_category_black_friday.csv`*

## 3. Cart abandonment and price
A carted item is abandoned if the session that carted it never buys it. Price bands are quartiles of each product's price within its own category, so category mix can't pose as a price effect. Only fully tracked days count.

![Abandonment, priciest vs cheapest quartile](charts/q2_abandonment_price_band.png)

Seven categories have at least 1,000 carted items in both the priciest and cheapest quartile. In five, the priciest quartile is abandoned *less*: electronics −15.6 pp, unknown −14.2, apparel −7.6, computers −7.1 and kids −6.2. Only appliances go the other way (+2.6 pp, CI +0.5 to +4.7), and furniture shows no detectable difference. In electronics the outlier is the cheapest quartile: 61.4% of those items are abandoned, compared with 46–47% in each of the others.

*Source: `results/q2_abandonment_by_band.csv`, `results/q2_band_contrast.csv`*

## 4. Recommendations
These are observational results, so each recommendation is a test to run, not a proven cause.
- **For the data team: alert on funnel shape, not just row counts.** Every faulty day had plenty of rows. The pipeline now has two warnings: buying sessions without a cart event above 10%, and days with carts but no purchases. On this data they flag 41 of the 42 faulty days and none of the 19 healthy ones. They miss Nov 14, when carts more than doubled but purchases looked normal.
- **Test top-of-funnel levers for the next sale.** Cart reach moved and cart-to-purchase didn't, so compare promoted listings and price badges with checkout incentives in an A/B test.
- **Test how cheap electronics are presented at checkout.** Try offering the cheapest quartile as add-ons to a larger order.
- **Test financing or up-front delivery quotes on expensive appliances,** the one category where the priciest items are abandoned more.

## 5. Caveats
- **One Black Friday, six days.** The intervals reflect variation between days in this one season. They can't say what another year would look like.
- **Nearby days are correlated,** so even the day-level intervals are somewhat optimistic.
- **"Session" is the dataset's session ID.** 0.28% end on a later calendar day than they start, and the longest spans 60 days. The median lasts 61 seconds. Sessions are dated by their first event.
- **There are no order IDs.** "Purchases" are purchase events.
- **Price bands use each product's last price of the month,** which in November may be a Black Friday price.
- **The fault dates were found by looking at this data.** The 10% threshold was then set between the healthy maximum (3.6%) and the faulty minimum (10.6%).
- **Scope:** one store, two months of 2019. CI runs on synthetic data; these numbers come from the real dataset in Databricks.

## Method
Each comparison is a difference between two pooled rates. Its interval treats the **day** as the independent unit, because sessions on one day share its traffic, promotions and tracking. Standard errors come from day-to-day variation, with Welch degrees of freedom for separate periods and day-paired differences for price bands. Groups under 1,000 observations are excluded.

`python analysis/compare.py` reproduces every comparison from the committed daily extracts, with no Databricks account.
