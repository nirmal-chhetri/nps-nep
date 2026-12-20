# NEPSE historical screen protocol

The study team chose this rule after earlier, different experiments on these archives. The following choices were recorded before calculating this screen's returns. This local record has no independent registration or timestamp. All results are exploratory.

## Data and clock

* Use the Regmi v7 By_Date archive from 2016 through 30 June 2022. Start decisions on the first available date on or after 1 January 2019. Use Sapkota v1 independently from 11 August 2025 through 17 April 2026. Start its decisions on its fiftieth archive date. No price history crosses the gap. Use all available archive dates as session proxies, including dates that subsequently fail price quality checks.
* Use the Regmi security directory as a fixed historical proxy. Match on exact name in Regmi and exact ticker in Sapkota. Require both a symbol and a sector. Remove listed mutual funds, corporate debentures and preferred stocks. The directory can omit companies that disappeared, keep stale categories or conflate reused tickers.
* Collapse identical rows and discard every row in remaining duplicate date-symbol keys. Prices, trades, volume, and turnover must be positive. Require low ≤ close ≤ high, absolute difference error ≤ NPR 0.005, and absolute daily change from the stated reference ≤ 10.1%. This is an archive screen, not a statement about legal limits. Require exact prior-close continuity at each link, without interpolation or assumed corporate adjustments.

## Decisions and comparisons

* At each decision close t require 50 consecutive valid closes, including t, with all 49 links intact and NPR 1,000,000 or greater mean reported turnover on the last 20 dates. Include t in both arithmetic moving averages.
* Select only when close > SMA50, SMA20 > SMA50 and close[t] / close[t−20] − 1 > 0. Rank by that 20-session change from highest to lowest, then ticker in alphabetical order for ties. Reserve one fifth per selected share for up to five shares. Leave unused slots in cash. No substitutions after a failed entry.
* Give every eligible name equal weight in the comparison, before applying the trend filters. A second control is cash with a zero return. All arms share the same clock, costs and data checks. Empty baskets have a zero return.
* Decide every ten archive dates, starting as above. Hypothesize entry at the next session close t+1, exit at t+11, with only complete calendar windows. This is ten close-to-close changes. The adjacent cohorts touch only at the exit and next entry. The trades are simulated from closing prices because Regmi lacks opens. Use the same timing in Sapkota for comparability. No execution at the deciding close, fractional shares allowed, no borrowing. Charge all filled round trips, including repeated names. Assume immediate reinvestment. No interest, dividends, recovery of corporate rights, or separate taxes.
* Missing or invalid next closes or a broken link at entry leave their slot in cash. Any missing, invalid or broken link after entry makes that slot's outcome unresolved. Keep its weight and charge its costs. Use a transparent zero gross return placeholder, and repeat at −10% and −30% per unresolved slot. Also test −30% on the screen with the control at zero. These are reporting scenarios, not statistical bounds or actual exits. Attribute each failure to its first offending link. As an execution stress, also skip entries rising 9.9% or more from the previous close. Report near-limit exit declines, but assume fills where otherwise valid. These metrics cannot show which closing trades could have been filled.

## Measures specified in advance

Subtract 0%, 0.5%, 1% or 1.5% of each entered initial notional for total round-trip friction, including on unresolved slots. Use 1% for the primary descriptive comparison. These are hypothetical all-in cost scenarios, not a fee schedule.

Report issued, entered and resolved positions, mean entered capital fraction, unresolved weights, dates, costs, mean cycle return, compounded outcome, fraction of positive cycles, worst cycle and most negative drawdown at cycle boundaries relative to the running peak starting at one. Give each cycle equal weight, including cash-only periods. No interpolation within a cycle. No annualization.

Compute paired mean cycle differences versus both controls and 95% percentile intervals by jointly resampling circular blocks of three cycles, 5,000 replicates, seed 20260511. Report estimates without intervals for samples under 12 cycles. The interval is approximate and assumes locally stable dependence. It cannot resolve missing positions, repeated historical testing or multiple market regimes. Show outcomes by decision year descriptively. Neither the annual slices nor the later sample are for tuning. No result can establish live suitability.
