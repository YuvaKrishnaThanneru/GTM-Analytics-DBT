"""Simulated go-to-market data for a consumption-priced data platform company.

Everything is synthetic. Sources mimic a CRM (accounts, reps, opportunities, stage history),
a contracts system and a product usage pipeline. A few problems are planted on purpose
(see PLANTED) so the dbt tests and monitors can be checked against a known answer.
"""
from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data/raw"
PLANTED = {
    "duplicate_opportunity_rows": 12,          # CRM sync wrote some opportunities twice
    "closed_won_missing_amount": 6,
    "negative_usage_rows": 9,
    "usage_gap_region": "EMEA",                # usage pipeline dropped EMEA for three days
    "usage_gap_days": ("2026-10-14", "2026-10-16"),
}


def main(seed: int = 3) -> None:
    rng = np.random.default_rng(seed)
    OUT.mkdir(parents=True, exist_ok=True)
    loaded_at = "2026-12-01 06:00:00"

    reps = pd.DataFrame({"rep_id": [f"R{i:03d}" for i in range(40)],
                         "rep_name": [f"Rep {i:03d}" for i in range(40)],
                         "region": np.repeat(["NA", "EMEA", "APJ"], [20, 12, 8]),
                         "team": rng.choice(["New Business", "Expansion"], 40),
                         "annual_quota_usd": rng.choice([1.2e6, 1.5e6, 2.0e6], 40)})

    n = 600
    seg = rng.choice(["Enterprise", "Commercial", "SMB"], n, p=[0.2, 0.35, 0.45])
    region = rng.choice(["NA", "EMEA", "APJ"], n, p=[0.55, 0.28, 0.17])
    owner = [rng.choice(reps[reps.region == r].rep_id) for r in region]
    accounts = pd.DataFrame({"account_id": [f"A{10000 + i}" for i in range(n)], "account_name": [f"Account {i:04d} Inc" for i in range(n)],
                             "segment": seg, "region": region,
                             "industry": rng.choice(["Healthcare", "Financial services", "Retail", "Technology", "Manufacturing"], n),
                             "created_at": (pd.Timestamp("2023-01-01") + pd.to_timedelta(rng.integers(0, 1000, n), unit="D")).date,
                             "owner_rep_id": owner, "_loaded_at": loaded_at})

    stages = ["Prospecting", "Qualification", "Proposal", "Negotiation"]
    opps, hist = [], []
    size = {"Enterprise": 400000, "Commercial": 120000, "SMB": 30000}
    for i in range(2400):
        a = accounts.iloc[rng.integers(n)]
        created = pd.Timestamp("2025-07-01") + pd.Timedelta(days=int(rng.integers(0, 520)))
        otype = rng.choice(["New", "Expansion", "Renewal"], p=[0.4, 0.4, 0.2])
        amount = round(float(size[a.segment] * rng.lognormal(0, 0.5)), -2)
        win_p = {"NA": 0.32, "EMEA": 0.26, "APJ": 0.22}[a.region] + (0.1 if otype == "Renewal" else 0)
        reached = rng.integers(0, 4) if rng.random() > 0.55 else 3
        t = created
        for s in stages[:reached + 1]:
            hist.append({"opportunity_id": f"O{50000 + i}", "stage": s, "changed_at": t})
            t += pd.Timedelta(days=int(rng.gamma(2.0, 9 if a.segment == "Enterprise" else 5)))
        closed = t <= pd.Timestamp("2026-11-30") and rng.random() < 0.8
        if closed:
            stage = "Closed Won" if (reached == 3 and rng.random() < win_p * 2.2) else "Closed Lost"
            hist.append({"opportunity_id": f"O{50000 + i}", "stage": stage, "changed_at": t})
        else:
            stage = stages[reached]
        opps.append({"opportunity_id": f"O{50000 + i}", "account_id": a.account_id, "owner_rep_id": a.owner_rep_id,
                     "opportunity_type": otype, "stage": stage, "amount_usd": amount,
                     "created_date": created.date(), "close_date": (t if closed else t + pd.Timedelta(days=30)).date(),
                     "_loaded_at": loaded_at})
    opps = pd.DataFrame(opps)
    cw = opps[opps.stage == "Closed Won"].sample(PLANTED["closed_won_missing_amount"], random_state=seed).index
    opps.loc[cw, "amount_usd"] = np.nan
    opps = pd.concat([opps, opps.sample(PLANTED["duplicate_opportunity_rows"], random_state=seed)], ignore_index=True)
    hist = pd.DataFrame(hist)

    # contracts for accounts with won deals
    won = opps.dropna(subset=["amount_usd"])
    won = won[won.stage == "Closed Won"].drop_duplicates("opportunity_id")
    contracts = pd.DataFrame({"contract_id": [f"K{70000 + i}" for i in range(len(won))], "account_id": won.account_id.values,
                              "start_date": won.close_date.values,
                              "end_date": [(pd.Timestamp(d) + pd.Timedelta(days=365)).date() for d in won.close_date.values],
                              "committed_usd": won.amount_usd.values, "price_per_credit_usd": 3.0})

    # daily usage for accounts with a contract
    days = pd.date_range("2026-06-01", "2026-11-30", freq="D")
    rows = []
    for c in contracts.itertuples():
        s, e = pd.Timestamp(c.start_date), pd.Timestamp(c.end_date)
        daily = c.committed_usd / c.price_per_credit_usd / 365
        pace = rng.uniform(0.7, 1.2)
        growth = rng.uniform(-0.0015, 0.0025)
        reg = accounts.set_index("account_id").loc[c.account_id, "region"]
        for k, d in enumerate(days):
            if d < s or d > e:
                continue
            if reg == PLANTED["usage_gap_region"] and PLANTED["usage_gap_days"][0] <= str(d.date()) <= PLANTED["usage_gap_days"][1]:
                continue
            credits = daily * pace * (1 + growth) ** k * (0.75 if d.dayofweek >= 5 else 1.0) * rng.lognormal(0, 0.15)
            rows.append((c.account_id, d.date(), round(credits, 2)))
    usage = pd.DataFrame(rows, columns=["account_id", "usage_date", "credits_consumed"])
    neg = rng.choice(len(usage), PLANTED["negative_usage_rows"], replace=False)
    usage.loc[neg, "credits_consumed"] *= -1
    usage["_loaded_at"] = loaded_at

    for name, df in {"accounts": accounts, "reps": reps, "opportunities": opps, "opportunity_history": hist,
                     "contracts": contracts, "daily_usage": usage}.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
    print({k: len(v) for k, v in {"accounts": accounts, "opportunities": opps, "history": hist, "contracts": contracts, "usage": usage}.items()})


if __name__ == "__main__":
    main()
