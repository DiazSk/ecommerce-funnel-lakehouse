# How this project evolved

## V1 (tag `v1-postgres-synthetic`)
Airflow → S3 → Postgres → dbt → Metabase on **synthetic** Faker data (5,000
orders). A self-audit found claims the code didn't back up: CI had been red since
April 2026, an SCD2 dimension was joined on current rows only, the benchmark
numbers had never been measured, and there were partition settings Postgres
ignores. The V1 fixes (green CI, real SCD2 via a dbt snapshot, removal of the
unverified claims) were merged before V1 was tagged.

## Why V2
Synthetic data can't produce findings. V2 rebuilds the same idea on **109.8M
real events** and adds an analysis layer that answers two business questions
with confidence intervals.

## What changed
| | V1 | V2 |
|---|---|---|
| Data | Faker, 5,000 orders | REES46, 109.8M events (Oct–Nov 2019) |
| Platform | Airflow + AWS S3 + Postgres | Databricks Free Edition (Workflows, Unity Catalog, Delta) |
| Transform | Python loaders | PySpark with a month-scoped `replaceWhere` guard |
| Models | dbt on Postgres | dbt on Databricks SQL; incremental sessions |
| CI | dbt on a seeded Postgres | dbt on local Spark + Delta with a synthetic fixture |
| Output | Metabase dashboards | Memo with effect sizes and day-level CIs, GitHub Pages dashboard |

## What real data surfaced
Three issues that synthetic data could never have produced:
- **Session IDs span weeks.** A dbt test comparing the incremental `fct_sessions`
  with a from-scratch aggregation found 2,951 stale sessions. The model now
  recomputes every session with events in the loaded month.
- **A tracking gap on Nov 14–17.** On Nov 15 the store logged 468,262 carts and no
  purchases. V2 found this one and excluded it.
- **A change in cart logging on Nov 8.** V2 missed this one, and its first headline
  (+2.5 pp cart reach) was too high because of it. A later review of the daily
  numbers found it. The corrected figure is +1.45 pp, and a daily check on the
  funnel's shape now covers both faults.

## Seven months (V3)
V3 loads October 2019 to April 2020: 410.3M events. Four things came out of it:
- **The tracking checks got a real test.** Thresholds were committed first, then five unseen months were loaded. The checks caught 5 of 20 faulty days with no false alarms, and the misses led to two better rules.
- **Products are kept per month.** In December the store re-filed 56% of the products it sold in both months. A "latest attributes" table would have moved November's sales into December's categories.
- **Day partitions stayed, after a benchmark.** On all 410.3M rows, liquid clustering
  by date and session halved the slowest query, rebuilding the sessions a month
  touched (14.7 s to 7.3 s). It read 27% to 51% more data on the other two queries
  tested. Seven seconds off a load that takes 6 to 11 minutes didn't justify
  rewriting 24 GB ([results](analysis/benchmarks/layout.csv),
  [script](analysis/benchmark_layout.py)).
- **Ingest needs no login.** Files stream from the dataset author's site straight into Databricks, so there are no Kaggle credentials to store.

## Platform history
The first V2 design targeted AWS (S3 + Athena), then Azure (ADLS + Azure SQL).
Both free-tier accounts expired or ran out of credit. V2 runs on Databricks Free
Edition so it costs nothing and doesn't expire, and CI needs no cloud account at
all.
