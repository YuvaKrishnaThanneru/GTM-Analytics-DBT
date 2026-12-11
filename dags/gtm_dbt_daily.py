"""Daily GTM build: load raw extracts, check freshness, build and test the dbt models, publish the readout.

Works with Airflow 2.x and 3.x. Paths and the dbt target come from Airflow Variables.
"""
from datetime import datetime, timedelta
try:
    from airflow.sdk import DAG, Variable                    # Airflow 3
    from airflow.providers.standard.operators.bash import BashOperator
except ImportError:                                           # Airflow 2
    from airflow import DAG
    from airflow.models import Variable
    from airflow.operators.bash import BashOperator

PROJECT = "{{ var.value.gtm_project_dir }}"
TARGET = "{{ var.value.get('gtm_dbt_target', 'prod') }}"
DBT = f"cd {PROJECT} && dbt --no-use-colors"

with DAG(
    dag_id="gtm_dbt_daily",
    start_date=datetime(2026, 12, 1),
    schedule="0 7 * * *",
    catchup=False,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=10)},
    tags=["gtm", "dbt", "data-quality"],
) as dag:
    freshness = BashOperator(task_id="source_freshness", bash_command=f"{DBT} source freshness --profiles-dir . --target {TARGET}")
    build = BashOperator(task_id="dbt_build", bash_command=f"{DBT} build --profiles-dir . --target {TARGET}")
    readout = BashOperator(task_id="publish_readout", bash_command=f"cd {PROJECT} && python scripts/report.py")
    freshness >> build >> readout
