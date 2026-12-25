# Cash and Position Reconciliation Break Ageing and Control Tracker

Simulated portfolio project. Internal books and the custodian record are generated in `analysis.py` with a fixed seed; no real client or custodian data are used.

## Question
Which reconciliation breaks matter: the frequent small ones, or the aged ones that signal a control gap?

## Method
9,600 simulated cash and position lines across 240 accounts and four currencies. Breaks are injected by cause (timing, price, quantity, corporate action pending, fee or tax, FX rate), with a small set of operationally messy accounts. Each break carries a value and an age in business days.

## Finding
92.3% of lines matched clean. The 735 breaks (7.7%) carried USD 14.8m of break value, but 259 breaks (35.2%, USD 2.6m) were aged over 5 business days, mostly quantity differences and pending corporate actions with median ages of 7 and 8 days. Timing differences were the largest cause at 25.3% yet cleared fast (median 2 days). The top 10 accounts held 28.8% of break value, and messy accounts broke at 22.6% against 6.5% elsewhere, so RCA belongs on specific accounts, not the whole book.

## Action and impact (scenario)
An auto-match tolerance for price, FX and fee breaks under USD 500, plus same-day netting of 65% of timing breaks against pending settlements, cleared 198 breaks, a 26.9% reduction. Aged breaks barely moved (259 to 248), which is the point: tolerance rules cut noise, while aged quantity and corporate action breaks still need named owners and escalation.

## Run
`python3 analysis.py` writes `outputs/simulated_reconciliation_lines.csv`, cause, age-bucket and account summaries, `outputs/metrics.json` and a run log.

## Limits
Break rates, ages and clear rates are stated simulation assumptions. The control design lesson transfers; the exact percentages do not.
