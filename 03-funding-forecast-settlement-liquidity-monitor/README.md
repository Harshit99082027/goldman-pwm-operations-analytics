# Funding Forecast and Settlement Liquidity Shortfall Early Warning

Simulated portfolio project. Daily buy settlements, sell proceeds and available cash are generated in `analysis.py` with a fixed seed; no real account data are used.

## Question
How much funding does a private wealth settlement book really need each day, and can shortfalls be flagged the day before?

## Method
60 simulated accounts over 180 business days (10,800 account-days) in USD, EUR and GBP. Gross funding need is buy settlements minus available cash; net need also credits the share of sell proceeds that settle in time. A trailing 10-day buy forecast with weekday adjustment is trained on 90 days and tested on the next 90. An account is flagged when forecast buys exceed 80% of cash plus available sells, keeping a 20% safety buffer.

## Finding
59.6% of account-days were short on a gross basis, falling to 30.2% once available sell proceeds were netted. Mean daily funding need fell 56.1%, from USD 4.0m to USD 1.8m, and peak daily need fell 39.3%, from USD 9.0m to USD 5.4m, so netting discipline is worth more than larger cash buffers. The forecast median absolute error was 29.8%, honest evidence that daily buy flow is lumpy.

## Action and impact (scenario)
The 80% buffer early-warning flag caught 70.1% of actual shortfall account-days in the test window at 46.4% precision. That precision is too low for a hard stop, so the right control is a morning watchlist for funding checks, not automatic blocking of client trades.

## Run
`python3 analysis.py` writes `outputs/simulated_daily_funding.csv`, daily and currency summaries, `outputs/metrics.json` and a run log.

## Limits
Cash buffers, sell availability and flow volatility are stated simulation assumptions. Netting and watchlist design transfer to a real book; the dollar figures do not.
