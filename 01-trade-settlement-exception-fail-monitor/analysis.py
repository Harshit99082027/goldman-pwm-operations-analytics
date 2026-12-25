"""Simulated PWM trade settlement exception and fail monitor.

All data are simulated for portfolio purposes. No real client, custodian or
firm data are used. Run: python3 analysis.py
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(20261225)
OUT = Path(__file__).parent / "outputs"
OUT.mkdir(exist_ok=True)
N = 12000

entity = rng.choice(["Entity A", "Entity B", "Entity C"], N, p=[0.46, 0.34, 0.20])
asset = rng.choice(["Equity", "Fixed Income", "Mutual Fund", "Alternatives"], N,
                   p=[0.42, 0.31, 0.19, 0.08])
currency = rng.choice(["USD", "EUR", "GBP", "JPY"], N, p=[0.68, 0.15, 0.11, 0.06])
channel = rng.choice(["Electronic", "Manual instruction", "Email instruction"], N,
                     p=[0.72, 0.18, 0.10])
value = rng.lognormal(mean=11.4, sigma=1.05, size=N)  # USD
value = np.where(asset == "Alternatives", value * 2.4, value)

# Exception probabilities depend on channel and asset complexity.
base = np.select([channel == "Electronic", channel == "Manual instruction"], [0.035, 0.11], 0.16)
base = base + np.where(asset == "Alternatives", 0.07, 0) + np.where(currency != "USD", 0.02, 0)
has_exception = rng.random(N) < base
causes = ["Missing standing settlement instructions", "Amount mismatch",
          "Quantity mismatch", "Late affirmation", "Funding shortfall", "Duplicate instruction"]
cause = np.where(has_exception,
                 rng.choice(causes, N, p=[0.27, 0.22, 0.14, 0.18, 0.13, 0.06]), "None")
# Fail (not settled on intended date) is concentrated in unresolved exceptions.
fail_p = np.where(has_exception, 0.34, 0.004)
fail_p = fail_p + np.where(cause == "Funding shortfall", 0.25, 0)
failed = rng.random(N) < fail_p
# Resolution hours: exceptions take analyst time, fails take more.
hours = np.where(has_exception, rng.gamma(2.2, 0.55, N), rng.gamma(1.5, 0.04, N))
hours = hours + np.where(failed, rng.gamma(2.0, 0.8, N), 0)

df = pd.DataFrame({"entity": entity, "asset_class": asset, "currency": currency,
                   "channel": channel, "value_usd": value.round(2),
                   "exception_cause": cause, "has_exception": has_exception,
                   "failed_on_intended_date": failed, "resolution_hours": hours.round(2)})
df.to_csv(OUT / "simulated_trades.csv", index=False)

exc = df[df.has_exception]
by_cause = exc.groupby("exception_cause").agg(
    exceptions=("value_usd", "size"), value_usd=("value_usd", "sum"),
    fails=("failed_on_intended_date", "sum"), hours=("resolution_hours", "sum")).reset_index()
by_cause["share_of_exceptions_pct"] = 100 * by_cause.exceptions / len(exc)
by_cause = by_cause.sort_values("exceptions", ascending=False)
by_cause.to_csv(OUT / "exceptions_by_cause.csv", index=False)

by_channel = df.groupby("channel").agg(
    trades=("value_usd", "size"), exception_rate_pct=("has_exception", lambda s: 100 * s.mean()),
    fail_rate_pct=("failed_on_intended_date", lambda s: 100 * s.mean())).reset_index()
by_channel.to_csv(OUT / "rates_by_channel.csv", index=False)

by_asset = df.groupby("asset_class").agg(
    trades=("value_usd", "size"), exception_rate_pct=("has_exception", lambda s: 100 * s.mean()),
    fail_rate_pct=("failed_on_intended_date", lambda s: 100 * s.mean())).reset_index()
by_asset.to_csv(OUT / "rates_by_asset_class.csv", index=False)

# Scenario: pre-settlement SSI validation plus amount tolerance check.
# Assumes 70% of missing-SSI and 55% of amount-mismatch exceptions are caught
# before settlement date; their fail and hours profile falls to clean-trade level.
prevented = ((cause == "Missing standing settlement instructions") & (rng.random(N) < 0.70)) | \
            ((cause == "Amount mismatch") & (rng.random(N) < 0.55))
scenario_fail = failed.copy()
scenario_fail[prevented] = rng.random(prevented.sum()) < 0.004
scenario_hours = hours.copy()
scenario_hours[prevented] = rng.gamma(1.5, 0.04, prevented.sum())

manual = df[df.channel != "Electronic"]
metrics = {
    "simulated_trades": int(N),
    "total_value_usd_m": round(df.value_usd.sum() / 1e6, 1),
    "straight_through_pct": round(100 * (1 - df.has_exception.mean()), 1),
    "exceptions": int(df.has_exception.sum()),
    "exception_rate_pct": round(100 * df.has_exception.mean(), 1),
    "exception_value_usd_m": round(exc.value_usd.sum() / 1e6, 1),
    "fails": int(df.failed_on_intended_date.sum()),
    "fail_rate_pct": round(100 * df.failed_on_intended_date.mean(), 2),
    "fail_value_usd_m": round(df.loc[df.failed_on_intended_date, "value_usd"].sum() / 1e6, 1),
    "top_two_causes_share_pct": round(by_cause.head(2).share_of_exceptions_pct.sum(), 1),
    "top_cause": by_cause.iloc[0].exception_cause,
    "top_cause_share_pct": round(by_cause.iloc[0].share_of_exceptions_pct, 1),
    "manual_email_exception_rate_pct": round(100 * manual.has_exception.mean(), 1),
    "electronic_exception_rate_pct": round(100 * df.loc[df.channel == "Electronic", "has_exception"].mean(), 1),
    "alternatives_exception_rate_pct": round(100 * df.loc[df.asset_class == "Alternatives", "has_exception"].mean(), 1),
    "equity_exception_rate_pct": round(100 * df.loc[df.asset_class == "Equity", "has_exception"].mean(), 1),
    "scenario_prevented_exceptions": int(prevented.sum()),
    "scenario_exception_rate_pct": round(100 * (df.has_exception.sum() - prevented.sum()) / N, 1),
    "scenario_fails": int(scenario_fail.sum()),
    "scenario_fail_reduction_pct": round(100 * (failed.sum() - scenario_fail.sum()) / failed.sum(), 1),
    "scenario_hours_saved": round(float(hours.sum() - scenario_hours.sum()), 0),
    "resolution_hours_total": round(float(hours.sum()), 0),
}
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
print(json.dumps(metrics, indent=2))
print(by_cause.to_string(index=False))
print(by_channel.to_string(index=False))
print(by_asset.to_string(index=False))
