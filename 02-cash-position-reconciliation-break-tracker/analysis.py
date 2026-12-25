"""Simulated cash and position reconciliation break ageing tracker.

All data are simulated for portfolio purposes. Internal books are compared
with a simulated custodian record. Run: python3 analysis.py
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(20261226)
OUT = Path(__file__).parent / "outputs"
OUT.mkdir(exist_ok=True)
N = 9600

account = rng.integers(1, 241, N)  # 240 simulated client accounts
record_type = rng.choice(["Cash", "Position"], N, p=[0.38, 0.62])
currency = rng.choice(["USD", "EUR", "GBP", "JPY"], N, p=[0.66, 0.16, 0.12, 0.06])
internal_value = rng.lognormal(mean=10.6, sigma=1.15, size=N)

# A small set of accounts is operationally messy, creating concentration.
messy = np.isin(account, rng.choice(np.arange(1, 241), 18, replace=False))
break_p = 0.045 + np.where(messy, 0.16, 0) + np.where(currency != "USD", 0.025, 0) \
          + np.where(record_type == "Position", 0.015, 0)
is_break = rng.random(N) < break_p
causes = ["Timing difference", "Price difference", "Quantity difference",
          "Corporate action pending", "Fee or tax difference", "FX rate difference"]
cause = np.where(is_break, rng.choice(causes, N, p=[0.30, 0.20, 0.16, 0.14, 0.11, 0.09]), "None")
# Break size as a share of record value; timing breaks are largest.
share = np.select([cause == "Timing difference", cause == "Quantity difference"],
                  [rng.uniform(0.4, 1.0, N), rng.uniform(0.05, 0.5, N)],
                  rng.uniform(0.001, 0.08, N))
break_value = np.where(is_break, internal_value * share, 0)
# Age in business days; corporate action and quantity breaks age longest.
age = np.zeros(N, dtype=int)
for c, lam in [("Timing difference", 1.2), ("Price difference", 2.5), ("Quantity difference", 6.5),
               ("Corporate action pending", 8.0), ("Fee or tax difference", 3.5), ("FX rate difference", 2.0)]:
    m = cause == c
    age[m] = rng.poisson(lam, m.sum()) + 1

df = pd.DataFrame({"account_id": account, "record_type": record_type, "currency": currency,
                   "internal_value_usd": internal_value.round(2),
                   "break_cause": cause, "is_break": is_break,
                   "break_value_usd": break_value.round(2), "age_business_days": age})
df.to_csv(OUT / "simulated_reconciliation_lines.csv", index=False)

br = df[df.is_break].copy()
br["age_bucket"] = pd.cut(br.age_business_days, [0, 2, 5, 10, 999],
                          labels=["0-2 days", "3-5 days", "6-10 days", "Over 10 days"])
by_cause = br.groupby("break_cause").agg(
    breaks=("break_value_usd", "size"), break_value_usd=("break_value_usd", "sum"),
    median_age_days=("age_business_days", "median"),
    aged_over_5d=("age_business_days", lambda s: int((s > 5).sum()))).reset_index()
by_cause["share_of_breaks_pct"] = 100 * by_cause.breaks / len(br)
by_cause = by_cause.sort_values("breaks", ascending=False)
by_cause.to_csv(OUT / "breaks_by_cause.csv", index=False)

by_age = br.groupby("age_bucket", observed=True).agg(
    breaks=("break_value_usd", "size"), break_value_usd=("break_value_usd", "sum")).reset_index()
by_age.to_csv(OUT / "breaks_by_age_bucket.csv", index=False)

by_account = br.groupby("account_id").agg(
    breaks=("break_value_usd", "size"), break_value_usd=("break_value_usd", "sum")).reset_index() \
    .sort_values("break_value_usd", ascending=False)
by_account.to_csv(OUT / "breaks_by_account.csv", index=False)

# Scenario: auto-match tolerance for small price/FX/fee breaks (under USD 500)
# plus same-day timing-break netting against pending settlements.
auto_cleared = br[(br.break_cause.isin(["Price difference", "FX rate difference", "Fee or tax difference"]))
                  & (br.break_value_usd < 500)]
timing_netted = br[(br.break_cause == "Timing difference") & (rng.random(len(br)) < 0.65)]
cleared_ids = set(auto_cleared.index) | set(timing_netted.index)
remaining = br.drop(index=list(cleared_ids))

metrics = {
    "simulated_lines": int(N),
    "accounts": int(df.account_id.nunique()),
    "clean_match_pct": round(100 * (1 - df.is_break.mean()), 1),
    "breaks": int(len(br)),
    "break_rate_pct": round(100 * df.is_break.mean(), 1),
    "break_value_usd_m": round(br.break_value_usd.sum() / 1e6, 1),
    "aged_over_5d_breaks": int((br.age_business_days > 5).sum()),
    "aged_over_5d_share_pct": round(100 * (br.age_business_days > 5).mean(), 1),
    "aged_over_5d_value_usd_m": round(br.loc[br.age_business_days > 5, "break_value_usd"].sum() / 1e6, 1),
    "top_cause": by_cause.iloc[0].break_cause,
    "top_cause_share_pct": round(by_cause.iloc[0].share_of_breaks_pct, 1),
    "top_two_causes_share_pct": round(by_cause.head(2).share_of_breaks_pct.sum(), 1),
    "top_10_accounts_value_share_pct": round(100 * by_account.head(10).break_value_usd.sum() / br.break_value_usd.sum(), 1),
    "messy_account_break_rate_pct": round(100 * df.loc[messy, "is_break"].mean(), 1),
    "other_account_break_rate_pct": round(100 * df.loc[~messy, "is_break"].mean(), 1),
    "scenario_cleared_breaks": int(len(cleared_ids)),
    "scenario_remaining_breaks": int(len(remaining)),
    "scenario_break_reduction_pct": round(100 * len(cleared_ids) / len(br), 1),
    "scenario_aged_over_5d_remaining": int((remaining.age_business_days > 5).sum()),
}
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
print(json.dumps(metrics, indent=2))
print(by_cause.to_string(index=False))
print(by_age.to_string(index=False))
