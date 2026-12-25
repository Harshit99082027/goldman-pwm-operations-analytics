# PWM Trade Settlement Exception and Fail Risk Monitor

Simulated portfolio project. All trades are generated in `analysis.py` with a fixed seed; no real client, custodian or firm data are used.

## Question
Where do private wealth trade settlements break before the intended settlement date, and which pre-settlement controls remove the most fails?

## Method
12,000 simulated trades across three booking entities, four asset classes, four currencies and electronic, manual and email instruction channels. Exceptions are injected with channel and asset dependent probabilities (missing standing settlement instructions, amount or quantity mismatch, late affirmation, funding shortfall, duplicates). A trade fails when it does not settle on the intended date, with fail probability concentrated in unresolved exceptions.

## Finding
Straight-through processing was 92.6%. The 891 exceptions (7.4%, USD 157.7m) produced 392 fails (3.27%, USD 80.6m). Missing standing settlement instructions (24.2%) and amount mismatches (23.1%) together were 47.4% of exceptions. Manual and email instructions broke at 13.9% against 4.9% electronic, and alternatives at 14.5% against 7.1% for equities, so channel and asset complexity, not volume, drive operational risk.

## Action and impact (scenario)
Pre-settlement standing settlement instruction validation plus an amount tolerance check, assumed to catch 70% of missing-instruction and 55% of amount-mismatch exceptions, prevented 262 exceptions. Exception rate fell from 7.4% to 5.2%, fails fell 24.0% from 392 to 298, and 474 analyst resolution hours were saved in the simulated book.

## Run
`python3 analysis.py` writes `outputs/simulated_trades.csv`, exception, channel and asset summaries, `outputs/metrics.json` and a run log.

## Limits
Probabilities and control catch rates are stated assumptions, not observed firm data. Results show where controls bite in this simulated book, not expected savings at any firm.
