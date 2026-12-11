"""Readout and charts from the dbt marts and test results."""
from pathlib import Path
import json
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#1f2937", "#6b7280", "#e5e7eb"


def style(ax, title, axis="y"):
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=10, fontweight="bold")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    c = duckdb.connect(str(ROOT / "gtm.duckdb"), read_only=True)
    img = ROOT / "docs/images"; img.mkdir(parents=True, exist_ok=True)
    cov = c.execute("select * from main.mart_pipeline_coverage order by region").df()
    burn = c.execute("select segment, burn_status, count(*) n, sum(committed_usd) commit from main.mart_contract_burn group by all").df()
    mon = c.execute("select * from main.mart_usage_monitor where region = 'EMEA' order by usage_date").df()
    wins = c.execute("""select region, sum(win_rate * closed_opportunities) / sum(closed_opportunities) as win_rate,
                        sum(closed_opportunities) as closed from main.mart_win_rates group by 1 order by 1""").df()
    rr = json.load(open(ROOT / "target/run_results.json"))
    tests = [r for r in rr["results"] if r["unique_id"].startswith("test.")]
    warns = [(r["unique_id"].split(".")[2], r["failures"]) for r in tests if r["status"] == "warn"]

    fig, ax = plt.subplots(figsize=(7.4, 3.2), dpi=150)
    ax.bar(cov.region, cov.coverage_ratio, color=[ORANGE if x < 3 else BLUE for x in cov.coverage_ratio], width=0.5)
    ax.axhline(3, color=INK, linewidth=0.9, linestyle="--"); ax.text(-0.4, 3.07, "3x planning bar", color=MUTED, fontsize=8)
    ax.set_ylabel("Open pipeline ÷ quarterly quota", color=MUTED, fontsize=9)
    ax.set_ylim(0, max(3.4, cov.coverage_ratio.max() * 1.15))
    below = (cov.coverage_ratio < 3).sum()
    style(ax, "Every region is below 3x pipeline coverage for next quarter" if below == len(cov) else f"{below} of {len(cov)} regions are below 3x pipeline coverage")
    fig.tight_layout(); fig.savefig(img / "pipeline-coverage.png"); plt.close(fig)

    order = ["Likely to run out early (expansion)", "On pace", "Under-using (renewal risk)", "No recent usage"]
    piv = burn.pivot_table(index="segment", columns="burn_status", values="commit", aggfunc="sum").reindex(columns=[o for o in order if o in burn.burn_status.unique()]).fillna(0) / 1e6
    fig, ax = plt.subplots(figsize=(7.4, 3.2), dpi=150)
    left = np.zeros(len(piv))
    for col, color in zip(piv.columns, [BLUE, "#9aa5b1", ORANGE, INK]):
        ax.barh(piv.index, piv[col], left=left, color=color, label=col, height=0.55, edgecolor="white", linewidth=1.5)
        left += piv[col].values
    ax.set_xlabel("Active committed spend ($M)", color=MUTED, fontsize=9)
    ax.legend(frameon=False, fontsize=7.5, loc="lower right")
    style(ax, "Where each segment's contracts are headed at today's usage pace", axis="x")
    fig.tight_layout(); fig.savefig(img / "contract-burn.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.4, 3.0), dpi=150)
    ax.plot(pd.to_datetime(mon.usage_date), mon.credits / 1000, color=BLUE, linewidth=1.4)
    an = mon[mon.is_anomaly]
    ax.scatter(pd.to_datetime(an.usage_date), an.credits / 1000, color=ORANGE, s=40, zorder=3, label="Flagged by monitor")
    ax.set_ylabel("EMEA credits per day (thousands)", color=MUTED, fontsize=9)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    style(ax, "The usage monitor caught three days of missing EMEA data")
    fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(img / "usage-monitor.png"); plt.close(fig)

    md = f"""# GTM analytics readout

*Simulated data for a consumption-priced data platform: 600 accounts, 40 reps, 2,400 opportunities, 761 contracts and 100K+ days of product usage. It shows the modeling and monitoring, not real company results.*

## Pipeline coverage for next quarter
| Region | Quarterly quota | Open pipeline | Coverage |
|---|---|---|---|
""" + "\n".join(f"| {r.region} | ${r.quarterly_quota_usd/1e6:.1f}M | ${r.open_pipeline_usd/1e6:.1f}M | {r.coverage_ratio:.1f}x |" for r in cov.itertuples()) + """

## Win rates (closed opportunities)
| Region | Closed | Win rate |
|---|---|---|
""" + "\n".join(f"| {r.region} | {int(r.closed)} | {r.win_rate:.0%} |" for r in wins.itertuples()) + """

## Contract burn at today's pace
| Status | Contracts | Committed spend |
|---|---|---|
""" + "\n".join(f"| {s} | {int(g.n.sum())} | ${g.commit.sum()/1e6:.1f}M |" for s, g in burn.groupby("burn_status")) + f"""

## Data quality: what the tests caught on this run
{sum(1 for t in tests if t['status'] == 'pass')} tests passed and {len(warns)} raised warnings, each pointing at a real problem in the source data:

| Test | Rows flagged |
|---|---|
""" + "\n".join(f"| `{n}` | {f} |" for n, f in warns) + """

Warnings don't stop the build: staging removes the duplicates and the invalid usage rows, and the failing rows are stored in the audit schema for the source owners.
"""
    (ROOT / "docs/readout.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
