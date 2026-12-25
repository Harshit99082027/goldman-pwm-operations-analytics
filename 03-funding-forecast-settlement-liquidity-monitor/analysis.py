"""Simulated funding forecast and settlement liquidity monitor.

All data are simulated for portfolio purposes. Daily buy settlement
obligations are forecast against available cash across simulated accounts
and currencies. Run: python3 analysis.py
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(20261227)
OUT = Path(__file__).parent / "outputs"
OUT.mkdir(exist_ok=True)
DAYS = 180
ACCOUNTS = 60

rows = []
for acct in range(1, ACCOUNTS + 1):
    currency = rng.choice(["USD", "EUR", "GBP"], p=[0.7, 0.18, 0.12])
    scale = rng.lognormal(mean=12.0, sigma=0.7)          # typical daily buys, USD
    cash_buffer_ratio = rng.uniform(0.55, 1.25)          # cash held vs typical buys
    for day in range(DAYS):
        weekday_factor = [1.25, 1.1, 1.0, 0.95, 0.8][day % 5]
        buys = scale * weekday_factor * rng.lognormal(0, 0.42)
        sells = scale * rng.uniform(0.35, 0.95) * rng.lognormal(0, 0.35)
        # Only part of sell proceeds settle in time to fund same-day buys.
        sells_available = sells * rng.uniform(0.45, 0.85)
        cash = scale * cash_buffer_ratio * rng.lognormal(0, 0.18)
        rows.append({"account_id": acct, "currency": currency, "day": day,
                     "buy_settlements_usd": buys, "sell_proceeds_usd": sells,
                     "sells_available_usd": sells_available, "available_cash_usd": cash})
df = pd.DataFrame(rows)
df["gross_funding_need_usd"] = np.maximum(df.buy_settlements_usd - df.available_cash_usd, 0)
df["net_funding_need_usd"] = np.maximum(
    df.buy_settlements_usd - df.available_cash_usd - df.sells_available_usd, 0)
df["shortfall_gross"] = df.gross_funding_need_usd > 0
df["shortfall_net"] = df.net_funding_need_usd > 0
df.to_csv(OUT / "simulated_daily_funding.csv", index=False)

# Forecast: trailing 10-day mean of buys per account, scaled by weekday factor
# estimated from the first 90 days, tested on the last 90 days.
df = df.sort_values(["account_id", "day"])
df["trailing_10d_buys"] = df.groupby("account_id").buy_settlements_usd.transform(
    lambda s: s.shift(1).rolling(10).mean())
train, test = df[df.day < 90], df[df.day >= 90].dropna(subset=["trailing_10d_buys"]).copy()
train = train.assign(wd=train.day % 5, ratio=train.buy_settlements_usd / train.trailing_10d_buys)
weekday = train.groupby("wd").ratio.median()
test["forecast_buys_usd"] = test.trailing_10d_buys * (test.day % 5).map(weekday)
test["abs_pct_error"] = (test.forecast_buys_usd - test.buy_settlements_usd).abs() / test.buy_settlements_usd
# Early warning: flag when forecast buys exceed 80% of cash plus available
# sells, keeping a 20% safety buffer before a shortfall actually occurs.
test["flagged"] = test.forecast_buys_usd > 0.8 * (test.available_cash_usd + test.sells_available_usd)
tp = int((test.flagged & test.shortfall_net).sum())
fp = int((test.flagged & ~test.shortfall_net).sum())
fn = int((~test.flagged & test.shortfall_net).sum())

daily = df.groupby("day").agg(
    gross_need_usd=("gross_funding_need_usd", "sum"),
    net_need_usd=("net_funding_need_usd", "sum"),
    accounts_short_gross=("shortfall_gross", "sum"),
    accounts_short_net=("shortfall_net", "sum")).reset_index()
daily.to_csv(OUT / "daily_funding_summary.csv", index=False)

by_currency = df.groupby("currency").agg(
    account_days=("day", "size"), shortfall_rate_pct=("shortfall_net", lambda s: 100 * s.mean()),
    net_need_usd=("net_funding_need_usd", "sum")).reset_index()
by_currency.to_csv(OUT / "funding_by_currency.csv", index=False)

metrics = {
    "simulated_account_days": int(len(df)),
    "accounts": ACCOUNTS, "days": DAYS,
    "gross_shortfall_rate_pct": round(100 * df.shortfall_gross.mean(), 1),
    "net_shortfall_rate_pct": round(100 * df.shortfall_net.mean(), 1),
    "peak_daily_gross_need_usd_m": round(daily.gross_need_usd.max() / 1e6, 1),
    "peak_daily_net_need_usd_m": round(daily.net_need_usd.max() / 1e6, 1),
    "peak_need_reduction_pct": round(100 * (1 - daily.net_need_usd.max() / daily.gross_need_usd.max()), 1),
    "mean_daily_gross_need_usd_m": round(daily.gross_need_usd.mean() / 1e6, 1),
    "mean_daily_net_need_usd_m": round(daily.net_need_usd.mean() / 1e6, 1),
    "mean_need_reduction_pct": round(100 * (1 - daily.net_need_usd.mean() / daily.gross_need_usd.mean()), 1),
    "forecast_median_abs_pct_error": round(100 * test.abs_pct_error.median(), 1),
    "early_warning_recall_pct": round(100 * tp / (tp + fn), 1) if tp + fn else None,
    "early_warning_precision_pct": round(100 * tp / (tp + fp), 1) if tp + fp else None,
    "test_shortfall_account_days": int(test.shortfall_net.sum()),
    "test_flagged_account_days": int(test.flagged.sum()),
}
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
print(json.dumps(metrics, indent=2))
print(by_currency.to_string(index=False))
