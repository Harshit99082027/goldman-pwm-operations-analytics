# Goldman PWM Operations Analytics

Three simulated private wealth operations projects by Harshit Kumar. All data are generated in code with fixed seeds; no real client, custodian or firm data are used.

1. `01-trade-settlement-exception-fail-monitor/` - straight-through processing, settlement exceptions and fails, and pre-settlement control scenarios.
2. `02-cash-position-reconciliation-break-tracker/` - cash and position reconciliation breaks, ageing, account concentration and auto-match tolerance scenarios.
3. `03-funding-forecast-settlement-liquidity-monitor/` - daily funding need, sell-proceeds netting and a shortfall early-warning watchlist.

Each folder has its own README with finding, action and impact, an `analysis.py` that regenerates every number, and `outputs/` with the simulated data, summaries and `metrics.json`.
