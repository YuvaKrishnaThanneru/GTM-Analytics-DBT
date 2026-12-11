# GTM Analytics with dbt

A dbt project that turns raw go-to-market data (CRM pipeline, contracts and daily product usage) into tested tables that sales and finance leaders can trust: pipeline coverage against quota, win rates, and how fast each customer is using up their committed spend.

The project runs on DuckDB so anyone can clone it and build it in seconds, and the same models point at Snowflake through a `prod` target.

> **The data is simulated.** It is modeled on a consumption-priced data platform (customers commit to annual spend and use credits against it). Four problems are planted in the raw data on purpose so the tests can be checked against a known answer.

## What it answers

| Question | Table |
|---|---|
| Do we have enough open pipeline to hit next quarter's quota in each region? | `mart_pipeline_coverage` |
| Where do we win, and how long do deals take? | `mart_win_rates` |
| Which customers will run out of credits early (expansion) and which are under-using (renewal risk)? | `mart_contract_burn` |
| Did usage data arrive normally yesterday, or did a feed break? | `mart_usage_monitor` |

![Pipeline coverage](docs/images/pipeline-coverage.png)
![Contract burn](docs/images/contract-burn.png)

## Data quality built in

Tests run on every build. Problems in source data raise warnings and store the failing rows in an audit schema, so the build keeps going and the source owner gets a clear list to fix.

| Check | Type | What it caught on the simulated data |
|---|---|---|
| Duplicate opportunity IDs in the CRM extract | `unique` on source | 12 duplicate rows (staging keeps one per ID) |
| Negative credit usage | custom generic test `non_negative` | 9 rows (excluded downstream) |
| Closed Won deal with no amount | singular test | 6 deals |
| Usage far outside its normal range | z-score monitor vs. a 28-day baseline | 3 days of missing EMEA usage |
| Every source opportunity lands exactly once | source-to-target macro `row_count_matches_source` | passes |
| Usage in the fact table ties back to the raw feed | singular reconciliation test | passes |
| Keys, relationships and allowed values | `unique`, `not_null`, `relationships`, `accepted_values` | pass |
| Source freshness | `loaded_at_field` with a 24-hour warning | — |

![Usage monitor](docs/images/usage-monitor.png)

`pytests/test_project.py` checks the checks: the build has no errors, each warning matches the number of problems planted, and the anomaly monitor flags only the planted gap.

## Model layers

![Lineage](docs/images/lineage.png)

- **Staging** (views): one model per source table. Types are cast, duplicates removed, invalid rows marked.
- **Intermediate** (views): time in each pipeline stage; valid usage priced at the contract rate.
- **Marts** (tables): `dim_accounts`, `fct_opportunities`, `fct_daily_consumption`, and the four reporting tables above.

The lineage chart is drawn from dbt's `manifest.json` by `scripts/lineage.py`.

## Run it

```bash
pip install -r requirements.txt
python scripts/generate_data.py           # writes the raw CSVs to data/raw
dbt build --profiles-dir .                # models + tests on DuckDB
python scripts/report.py                  # docs/readout.md and charts
python -m pytest -q pytests
```

To run on Snowflake, set `SNOWFLAKE_ACCOUNT` and `SNOWFLAKE_USER`, load the CSVs to a `RAW` schema, and use `dbt build --profiles-dir . --target prod`.

## Orchestration and CI

- `dags/gtm_dbt_daily.py`: Airflow DAG that checks source freshness, runs `dbt build`, then publishes the readout, daily at 7:00.
- `.github/workflows/dbt.yml`: builds and tests the project on every push and pull request.

## Files

```
models/staging/        sources.yml (freshness), stg_* models, schema tests
models/intermediate/   stage durations, priced usage
models/marts/          dimensions, facts, reporting tables
macros/tests.sql       non_negative and row_count_matches_source tests
tests/                 singular tests: missing amounts, anomalies, reconciliation
scripts/               data generator, readout, lineage chart
dags/                  Airflow DAG
docs/readout.md        latest readout
```
