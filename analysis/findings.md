# Did Black Friday change how shoppers buy? Only after fixing the tracking

*REES46 multi-category store. Black Friday study: Oct–Nov 2019, 109.8M events, 23.0M sessions. Tracking health and the December follow-up: Oct 2019 – Apr 2020, 410.3M events.*

Interactive version: [the dashboard](https://diazsk.github.io/ecommerce-funnel-lakehouse/). It can put the faulty days back in.

## TL;DR
- **The source changed how it logs carts on Nov 8.** On Nov 7, 67.1% of buying sessions had no cart event. On Nov 8 it was 0.7%. Cart numbers from before and after that date can't be compared.
- **Black Friday week sent more shoppers to the cart.** On fully tracked days, 11.8% of sessions reached the cart, compared with 10.3% before: **+1.45 pp** (95% CI +0.56 to +2.33).
- **The rise didn't fade, so don't credit it to Black Friday alone.** Cart reach on Dec 1–14 matched Black Friday week (−0.03 pp, CI −0.93 to +0.87), and Dec 15–31 was higher still (+1.75 pp). That fits a holiday season starting.
- **Once in the cart, they bought about as often as before:** 47.6% vs 46.6% (+1.06 pp, CI −0.27 to +2.40).
- **Purchase rate beat the weeks just before, not October.** It was 5.61%, compared with 4.81% on Nov 8–24 (+0.80 pp, CI +0.33 to +1.27), but October averaged 6.81%.
- **The tracking checks were tested on five months they had never seen.** They caught 5 of 20 faulty days with no false alarms, which showed two blind spots, now covered.
- **Pricier items are usually abandoned less, not more.** The priciest quarter of products is abandoned less than the cheapest in 4 of 6 categories (electronics −15.6 pp, CI −16.5 to −14.7). Appliances are the exception (+2.6 pp).

> **Correction.** The first version of this memo reported cart reach **+2.5 pp** and purchase rate **+0.36 pp**. Its baseline, Oct 28 – Nov 24, crossed the Nov 8 change, so 11 of its 24 days were missing most cart events. Its confidence intervals (±0.04 pp) also treated every session as independent, which made them roughly 20 times too narrow. [Section 1](#1-two-tracking-faults) shows how each version was built. Loading later months has since moved every figure slightly, because sessions that started in November can now be followed past Nov 30.

## 1. Two tracking faults

![Buying sessions with no cart event, per day](charts/q0_cart_tracking.png)

A shopper normally has to add an item to the cart before buying it, so nearly every buying session should have a cart event. That makes the share without one a direct check on cart logging.

| Days | Buying sessions with no cart event | Usable for |
|---|---|---|
| Oct 1 – Nov 7 | 41% to 69%, shifting in blocks of days | purchases only |
| Nov 8 – 13, Nov 18 – 30 | under 1% (2.8% on Black Friday) | everything |
| Nov 14 – 17 | carts logged, purchases missing or late | nothing |

**Fault 1: missing cart events, until Nov 7.** The share moves in steps that start and end at day boundaries, and it falls from 67.1% to 0.7% overnight. Cart events quadrupled that day (18,908 to 74,953) while total events rose 5%. Shoppers don't change like that; logging does.

**Fault 2: displaced purchases, Nov 14–17.** Nov 15 recorded 468,262 carts and no purchases. Nov 17 then recorded 185,195 purchases, about eight times a normal day, which looks like a backlog being written late.

What each baseline would have said about Black Friday week:

| Baseline | Cart reach | Purchase rate |
|---|---|---|
| Every day, Oct 28 – Nov 24 | −1.77 pp (−5.83 to +2.28) | −0.11 pp (−1.98 to +1.76) |
| Nov 14–17 removed (first published version) | +2.54 pp (+1.56 to +3.52) | +0.36 pp (−0.12 to +0.85) |
| **Both faults removed: Nov 8–24** | **+1.45 pp (+0.56 to +2.33)** | **+0.80 pp (+0.33 to +1.27)** |
| One week before only: Nov 18–24 | +1.36 pp (+0.45 to +2.27) | +0.60 pp (+0.13 to +1.08) |

The second row is the dangerous one. Its interval excludes zero, it points the right way, and it is still wrong, because a confidence interval can't detect a broken input.

*Source: `extracts/tracking_health_daily.csv`, `results/q3_baseline_choice.csv`, `queries/q0_anomaly_daily.sql`*

## 2. The funnel in Black Friday week
The baseline is Nov 8–24 without Nov 14–17 (13 days). Black Friday week is Nov 25–30 (6 days).

| | Baseline | Black Friday week | Difference (95% CI) |
|---|---|---|---|
| Sessions that reached the cart | 10.33% | 11.78% | +1.45 pp (+0.56 to +2.33) |
| Sessions that bought | 4.81% | 5.61% | +0.80 pp (+0.33 to +1.27) |
| Cart sessions that bought | 46.58% | 47.64% | +1.06 pp (−0.27 to +2.40) |
| Carted items abandoned | 55.41% | 54.29% | −1.12 pp (−2.20 to −0.03) |
| Sessions | 5,560,961 | 2,390,542 | |

Cart reach and purchase rate rose by similar proportions (14% and 17%), and the step from cart to purchase didn't clearly move. The small drop in abandonment is borderline, and it disappears against the week before alone (+0.13 pp, CI −0.61 to +0.88). The week's gain came from getting more shoppers to the cart.

**The purchase lift depends on the baseline.** Purchase events were logged normally in October, when 6.81% of sessions bought. Purchase rate then slid through early November as traffic grew. Black Friday week recovered part of that and was still 1.20 pp below October (CI −1.67 to −0.74). Calling it a lift is fair against the weeks just before, not against the autumn as a whole.

![Purchase rate change by category](charts/q1_purchase_rate_black_friday.png)

Purchase rate rose in 7 of 13 categories, led by electronics (+0.90 pp, CI +0.43 to +1.36), appliances (+0.71) and computers (+0.69). The other six show no detectable change: construction, auto, apparel, sport, and two small ones, medicine and stationery. "Unknown" means products with no category code.

*Source: `results/q1_overall_black_friday.csv`, `results/q1_category_black_friday.csv`*

### Did it last?
December's tracking is healthy on every day, so the same measures can be followed past Black Friday week.

| | Black Friday week | Dec 1–14 | Dec 15–31 |
|---|---|---|---|
| Sessions that reached the cart | 11.78% | 11.75% | 13.53% |
| Difference from Black Friday week (95% CI) | | −0.03 pp (−0.93 to +0.87) | +1.75 pp (+0.77 to +2.73) |
| Sessions that bought | 5.61% | 5.44% | 6.69% |
| Difference from Black Friday week (95% CI) | | −0.18 pp (−0.65 to +0.30) | +1.08 pp (+0.57 to +1.59) |

A promotion that pulled shoppers in for one week should be followed by a drop. There wasn't one. Black Friday week looks like the start of a rise that ran to the end of the year, and with one season of data its own effect can't be separated from that. The split at mid-month was chosen after seeing the data.

*Source: `results/q4_after_black_friday.csv`*

## 3. Cart abandonment and price
A carted item is abandoned if the session that carted it never buys it. Price bands are quartiles of each product's price within its own category, so category mix can't pose as a price effect. Only fully tracked days count.

![Abandonment, priciest vs cheapest quartile](charts/q2_abandonment_price_band.png)

Six categories have at least 1,000 carted items in both the priciest and cheapest quartile. In four, the priciest quartile is abandoned *less*: electronics −15.6 pp, unknown −14.2, apparel −7.9 and computers −7.1. Only appliances go the other way (+2.6 pp, CI +0.5 to +4.8), and furniture shows no detectable difference. In electronics the outlier is the cheapest quartile: 61.3% of those items are abandoned, compared with 46–47% in each of the others.

*Source: `results/q2_abandonment_by_band.csv`, `results/q2_band_contrast.csv`*

## 4. Testing the tracking checks on unseen months
The two checks in section 1 were written to fit faults already found, so catching those proves little. Their thresholds were committed before December to April were loaded, which makes those five months a fair test.

| Incident | What the source did | Days | Caught by first checks | Caught by current checks |
|---|---|---|---|---|
| Jan 1–3 | Purchases stopped for about two days | 3 | 1 | 2 |
| Feb 10–18 | Many purchases logged twice, about a second apart | 9 | 0 | 9 |
| Feb 27 – Mar 2 | Most views and carts missing, purchases intact | 5 | 4 | 4 |
| Apr 19–21 | Almost no purchases: 22 on Apr 20, against 113,881 carts | 3 | 0 | 2 |

**The first checks caught 5 of 20 faulty days and raised no false alarms on 132 healthy ones.** Two blind spots explain most of the misses:
- **"No purchases" was too literal.** April's outage let a few purchases through, so a rule that waits for exactly zero stayed silent. It now fires below 0.15 purchases per cart.
- **Nothing looked for extra events.** In February up to a third of purchases were repeats of the same session and product within 5 seconds, compared with 0.1% at most on healthy days. The timestamps differ, so exact deduplication keeps both. A third check now looks for these.

The current checks catch 17 of the 20, but they were tuned on these same days, so that isn't a test. The three they miss are partial: the first or last hours of an outage.

Late January is unexplained. Carts more than doubled on Jan 31 without more purchases, then faded over about a week. More shoppers were involved, so it may be a promotion, and it isn't marked as a fault.

*Source: `results/q5_tracking_incidents.csv`, `results/q5_monitoring_score.csv`*

## 5. Recommendations
These are observational results, so each recommendation is a test to run, not a proven cause.
- **For the data team: alert on funnel shape, not just row counts.** Every faulty day had plenty of rows. The pipeline now warns on three shapes: buying sessions without a cart event, too few purchases per cart, and purchases repeated within seconds. Section 4 shows what the first two caught and missed on months they had never seen.
- **Test top-of-funnel levers for the next sale.** Cart reach moved and cart-to-purchase didn't, so compare promoted listings and price badges with checkout incentives in an A/B test.
- **Test how cheap electronics are presented at checkout.** Try offering the cheapest quartile as add-ons to a larger order.
- **Test financing or up-front delivery quotes on expensive appliances,** the one category where the priciest items are abandoned more.

## 6. Caveats
- **One Black Friday, six days.** The intervals reflect variation between days in this one season. They can't say what another year would look like.
- **Nearby days are correlated,** so even the day-level intervals are somewhat optimistic.
- **"Session" is the dataset's session ID.** Followed through April, 1.6% of the study's sessions end on a later calendar day than they start, and the longest spans 211 days. The median lasts 62 seconds. Sessions are dated by their first event.
- **There are no order IDs.** "Purchases" are purchase events.
- **Price bands use each product's last price of the month,** which in November may be a Black Friday price.
- **The fault dates were found by looking at this data.** Sessions can run for weeks and are dated by their start, so loading a later month can still move an earlier day's figures slightly.
- **Categories changed in December.** The store re-filed 56% of the products sold in both November and December. Category results therefore stop at November, and the product table keeps each month's own categories.
- **Scope:** one store, October 2019 to April 2020. CI runs on synthetic data; these numbers come from the real dataset in Databricks.

## Method
Each comparison is a difference between two pooled rates. Its interval treats the **day** as the independent unit, because sessions on one day share its traffic, promotions and tracking. Standard errors come from day-to-day variation, with Welch degrees of freedom for separate periods and day-paired differences for price bands. Groups under 1,000 observations are excluded.

`python analysis/compare.py` reproduces every comparison from the committed daily extracts, with no Databricks account.
