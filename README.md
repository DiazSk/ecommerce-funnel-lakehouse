# E-commerce Funnel Lakehouse

[![CI](https://github.com/DiazSk/ecommerce-funnel-lakehouse/actions/workflows/ci.yml/badge.svg?branch=main&event=push)](https://github.com/DiazSk/ecommerce-funnel-lakehouse/actions/workflows/ci.yml?query=branch%3Amain+event%3Apush)

A data pipeline that loads **410.3 million real e-commerce events** (REES46, October 2019 to April 2020) into a tested Delta Lake model with PySpark and dbt on Databricks, checks the source's tracking for every day of data, and measures what Black Friday did to the shopping funnel.

📊 [Interactive dashboard](https://diazsk.github.io/ecommerce-funnel-lakehouse/) · 📝 [Findings memo](analysis/findings.md) · 🔁 [How this project evolved](MIGRATION.md)

- **The first published headline was wrong, and the project shows why.** Until Nov 7, 2019, most buying sessions in the source had no cart event: 67.1% that day, then 0.7% on Nov 8. A baseline that crossed that silent change inflated the first published result by about 75%.
- **The corrected result:** in Black Friday week, 11.8% of sessions reached the cart, up from 10.3% (**+1.45 pp**, 95% CI +0.56 to +2.33). It didn't fade in December, so it looks like the start of the holiday season rather than a Black Friday effect. The memo includes [the correction](analysis/findings.md).
- **The new tracking checks were tested on data they had never seen.** With thresholds committed first, five more months were loaded. The checks caught 5 of 20 faulty days with no false alarms, and the misses exposed two blind spots that newer rules now cover.
- **Loads are safe to repeat.** Each one is recounted against its source file, and loading October twice left the events, sessions, cart items and products tables identical.

![Buying sessions with no cart event, per day](analysis/charts/q0_cart_tracking.png)

## Architecture

![REES46 pipeline: data.rees46.com → Unity Catalog volume → raw_events (Delta) → dbt (stg_events, fct_sessions, dimensions, marts) on Databricks Free Edition, then committed daily aggregates → GitHub Pages dashboard](docs/diagrams/architecture.svg)

<sub>Source: [`docs/diagrams/architecture.html`](docs/diagrams/architecture.html)</sub>

Everything runs on Databricks Free Edition, at no cost. The pipeline is one Databricks Workflows job, `rees46_pipeline`, defined as code in a
Databricks Asset Bundle (`databricks.yml`, `resources/rees46.yml`). It's a
**historical backfill replay**, triggered once per month, not a live feed.
Re-running a month replaces it, and Delta rejects any row dated outside that month.
Each load is recounted against its source file and recorded in `load_audit`; if the
counts don't reconcile, the task fails and keeps the source file for a re-run.

### Run times

All seven months load in about 57 minutes of job time ([measurements](analysis/benchmarks/run_times.csv)):

| Month | Events written | Ingest | Transform | dbt build | Whole job |
|---|---|---|---|---|---|
| 2019-10 | 42.4M | 78 s | 115 s | 141 s | 5.6 min |
| 2019-11 | 67.4M | 114 s | 136 s | 129 s | 6.3 min |
| 2019-12 | 67.4M | 135 s | 200 s | 186 s | 8.7 min |
| 2020-01 | 55.8M | 122 s | 107 s | 221 s | 7.5 min |
| 2020-02 | 54.6M | 113 s | 107 s | 272 s | 8.2 min |
| 2020-03 | 56.2M | 113 s | 110 s | 329 s | 9.2 min |
| 2020-04 | 66.5M | 135 s | 129 s | 393 s | 11.0 min |

Ingest and transform don't slow down as history builds up. The dbt step does with history, from
about 2 minutes with two months loaded to 6.5 with seven, for the reason given below.

## Design decisions

- **Replace a month, don't append to it.** `replaceWhere` makes a re-run safe without a
  merge on 410M rows. The cost is that the smallest unit you can reload is a month.
- **Recompute whole sessions, even though it gets slower.** A session ID in this data can
  span up to 211 days, so a fixed look-back window would silently leave old sessions wrong.
  The incremental models rebuild every session the new month touches by searching all
  history, and the uniqueness and consistency tests scan it too. If the history kept
  growing, the first step would be to limit the tests to the loaded month and run the
  full scans on a schedule.
- **Keep product attributes per month.** In December the store re-filed 56% of the products
  it sold in both months. A "latest" product table would have moved November's sales into
  December's categories.
- **Stay on day partitions.** Liquid clustering halved the slowest of three benchmark queries
  (14.7 s to 7.3 s) but read 27% to 51% more data on the other two, so rewriting the
  table wasn't worth it ([results](analysis/benchmarks/layout.csv)).
- **Tracking checks warn, they don't block.** The faults are in the source, so failing the
  load wouldn't fix them. Faulty days are flagged in `dim_date` and left out of comparisons.
- **CI holds no cloud credentials.** It runs the same dbt models on local Spark and Delta.
  The cost is that deploying to Databricks is a manual command.

## Tech stack

| Layer | Tools |
|---|---|
| Source | REES46 clickstream, streamed as gzip from the author's site (`data.rees46.com`) into a Unity Catalog volume; no login needed |
| Platform | Databricks Free Edition: serverless jobs, Unity Catalog (catalog, schemas, volume), Serverless Starter SQL warehouse |
| Orchestration | Databricks Workflows job (`ingest → transform → dbt_build`), defined as a Databricks Asset Bundle and deployed with the Databricks CLI |
| Storage | Delta Lake, partitioned by `event_date`, month-scoped `replaceWhere` overwrites |
| Processing | PySpark on Databricks serverless |
| Transformation | dbt Core 1.12.5: `dbt-databricks` in production, `dbt-spark[session]` 1.11.0 in CI; incremental merge models |
| Testing | pytest; dbt generic, unit and singular tests |
| CI | GitHub Actions (Python 3.11, Java 17) running local Spark 3.5.3 + `delta-spark` 3.2.1 on synthetic fixtures |
| Code quality | black, isort, flake8, pre-commit |
| Analysis | Daily aggregates pulled through the Databricks Statement Execution API; comparisons with day-level 95% confidence intervals in Python (SciPy) |
| Visualization | matplotlib charts; a static HTML/CSS/JavaScript dashboard with hand-built SVG charts, generated by Python and hosted on GitHub Pages |

## Data model

| Model | Grain | Notes |
|---|---|---|
| `raw_events` | event | Delta, partitioned by `event_date`, exact duplicates removed |
| `load_audit` | load | rows read, duplicates dropped and rows written, per run |
| `fct_sessions` | session | incremental merge; recomputes every session with events in the loaded month |
| `fct_purchases` | purchase event | the source has no order IDs |
| `fct_cart_items` | session × carted product | incremental merge; whether the same session bought it |
| `dim_products_monthly` | product × month | that month's category and price quartile; the store re-filed much of its catalog in December, so "latest" attributes would rewrite earlier months |
| `dim_users` | user | first seen, first purchase |
| `dim_date` | day | known tracking faults and the two Black Friday comparison windows |
| `mart_tracking_health_daily` | day | buyers with no cart event, purchases per cart, repeated purchases; flags faulty days |
| `mart_funnel_daily` | session start date × category | a stage counts if the session reached it or any later stage |
| `mart_cart_abandonment` | category × price band × week | one row per product carted in a session |

## Analysis

The analysis asks three questions. Did Black Friday week change the funnel from
view to cart to purchase, and did it last? Does price drive cart abandonment within
a category? And can the tracking checks be trusted on data they haven't seen?

1. `analysis/run_queries.py` pulls daily aggregates from the SQL warehouse into
   `analysis/extracts/`.
2. `analysis/compare.py` turns them into the published comparisons in
   `analysis/results/`. It needs no Databricks account, so anyone can check them.
3. `analysis/build_site.py` builds the
   [dashboard](https://diazsk.github.io/ecommerce-funnel-lakehouse/), whose
   explorer can put the faulty days back in.

Intervals treat the day, not the session, as the independent unit. Millions of
sessions that share the same 19 days are not millions of independent observations.

## Quality

- **Source health:** `mart_tracking_health_daily` checks the funnel's shape, because
  row counts alone would have missed the Nov 8 change. The first two checks were frozen
  before December to April were loaded and scored on those months:
  5 of 20 faulty days caught, 0 false alarms in 132 healthy days. A third check and a
  looser purchase rule cover what they missed ([scorecard](analysis/results/q5_monitoring_score.csv)).
- **pytest:** covers the transform (dedupe, UTC, null-safe keys, month guard), the
  job tasks, the interval estimator (checked against SciPy's Welch and paired
  t-tests), the analysis runner and the dashboard build.
- **dbt:** unique, not-null and relationships tests, 8 unit tests, and singular
  tests: funnel monotonicity, unique grains, no `'None'` strings, and
  `fct_sessions` consistent with a from-scratch aggregation. That last test caught
  a real-data issue: REES46 session IDs can span weeks or months.
- **CI** (no cloud credentials): lint, pytest, and a two-month dbt build on local
  Spark + Delta over a **synthetic** fixture, because the dataset's license
  doesn't allow redistributing rows. CI also rebuilds the published results and
  dashboard from the committed extracts, and checks the figures quoted in the docs.

## Run it

```bash
brew tap databricks/tap && brew install databricks
databricks auth login --host <your-workspace-url>
databricks bundle deploy
for month in 2019-10 2019-11 2019-12 2020-01 2020-02 2020-03 2020-04; do
  databricks bundle run rees46_pipeline --params month=$month || break
done
python analysis/run_queries.py
```

Rebuild the results, charts and dashboard from the committed extracts, without Databricks:

```bash
pip install -r requirements-dev.txt
python analysis/compare.py && python analysis/make_charts.py && python analysis/build_site.py
```

## Tests

Local Spark + Delta (Java 17), no Databricks account needed:

```bash
pip install -r requirements-dev.txt
pytest -q
bash ci/run_dbt_ci.sh
```

## Data and limitations

[REES46 "eCommerce behavior data from multi category store"](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store)
published by the [REES46 Marketing Platform](https://rees46.com) (data © original
authors; only aggregates are published here). It covers one store
from October 2019 to April 2020. There are no order IDs or demographics, session IDs
can span months, and 62 of the 213 days have a known tracking fault.
See the memo's caveats.

The first version of this project (synthetic data on Postgres) is at tag
[`v1-postgres-synthetic`](https://github.com/DiazSk/ecommerce-funnel-lakehouse/tree/v1-postgres-synthetic).

## License

Code is under the [MIT License](LICENSE). The dataset is not covered by it.

## Contact

**Zaid Shaikh** · [GitHub](https://github.com/DiazSk) · [LinkedIn](https://www.linkedin.com/in/zaidshaikhengineer/)
