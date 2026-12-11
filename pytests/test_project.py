"""Checks that dbt runs clean and that every planted data problem is caught, and nothing else."""
import json
import subprocess
import sys
from pathlib import Path
import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from generate_data import PLANTED


@pytest.fixture(scope="module")
def run_results():
    subprocess.run([sys.executable, "scripts/generate_data.py"], cwd=ROOT, check=True)
    (ROOT / "gtm.duckdb").unlink(missing_ok=True)
    subprocess.run(["dbt", "build", "--profiles-dir", "."], cwd=ROOT, check=True, capture_output=True)
    return json.load(open(ROOT / "target/run_results.json"))


def test_no_errors(run_results):
    assert not [r for r in run_results["results"] if r["status"] in ("error", "fail")]


def test_warnings_match_planted_problems(run_results):
    warns = {r["unique_id"].split(".")[2]: r["failures"] for r in run_results["results"] if r["status"] == "warn"}
    assert warns["source_unique_raw_opportunities_opportunity_id"] == PLANTED["duplicate_opportunity_rows"]
    assert warns["non_negative_stg_daily_usage_credits_consumed"] == PLANTED["negative_usage_rows"]
    assert warns["assert_closed_won_has_amount"] == PLANTED["closed_won_missing_amount"]
    assert warns["assert_no_usage_anomalies"] == 3
    assert len(warns) == 4


def test_anomalies_are_the_planted_gap(run_results):
    c = duckdb.connect(str(ROOT / "gtm.duckdb"), read_only=True)
    rows = c.execute("select region, cast(usage_date as varchar) from main_dbt_test__audit.assert_no_usage_anomalies order by 2").fetchall()
    lo, hi = PLANTED["usage_gap_days"]
    assert all(r[0] == PLANTED["usage_gap_region"] and lo <= r[1] <= hi for r in rows)


def test_opportunities_deduplicated(run_results):
    c = duckdb.connect(str(ROOT / "gtm.duckdb"), read_only=True)
    n, d = c.execute("select count(*), count(distinct opportunity_id) from main.fct_opportunities").fetchone()
    assert n == d
