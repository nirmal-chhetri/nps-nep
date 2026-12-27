# Final NEPSE test | frozen before portfolio execution

One decision, one rule. The previous studies saw much of this price history. No
train/test independence is claimed. No parameter fitting, search, substitution
of an earlier Desk strategy, or new rule after seeing the returns. A failed
or inconclusive test ends development of the stock picker.

## Hurdle

Start with NPR 1,000,000 cash, no leverage or cash interest. Compare daily
wealth to the official NEPSE price series as mirrored in the pinned archive.
Use the last session on or before 17 December 2021 through 17 December 2026.
Five anniversary windows, with the last two reserved as the chronological
check. Also compare from the close immediately before the first purchase,
so years sitting out due to missing filings cannot earn a pass.

Continue only if all hold. Require positive net compound growth, a lead of
at least 2 percentage points annualized over NEPSE for the full window,
a lead in at least three of five years, a positive cumulative lead in the
last two years, a smaller or equal peak-to-trough daily drawdown, and a
positive lead from first deployment and under execution stress. Require the
lower bound of a paired 95% block bootstrap of daily relative log growth
to exceed zero (5,000 circular draws, 60 sessions, seed 1701). Diagnostic
only given regime changes and sparse independent quarters. Treat unresolved
material data errors or missing independent evidence as grounds against
deploying money even if performance passes.

## Quarterly investment policy

Decide at the first close on or after the 10th of March, June, September
and December, starting at the initial close instead for December 2021.
December 2026 is liquidation only. Use all filing symbols with ordinary
price histories, including inactive names. Never require a future exit.
Use the latest released fiscal quarter with a seven-calendar-day lag from
the latest attached submission. Require a plausible period that has ended,
age up to 120 days, positive EPS and book, absolute EPS/book at most one,
consistent reported profit signs, and no ambiguous latest record. Require
21 uninterrupted valid observations ending today and no price-reference
break since filing or in that 21-session window (0.02 percentage point
tolerance). Require median 20-day volume of at least 1,000 shares.

Within the same fiscal quarter across firms, require ten peers including
the subject. Average percentile ranks of book/price, EPS/book and change
in EPS/book versus the same fiscal quarter a year earlier. Prior-year
profitability can be negative. Require five usable pairs to rank growth,
otherwise use neutral 50th percentile for missing or unavailable growth.
Rank descending with alphabetical ties. Select ten names at most, two per
sector, using one unknown group for missing classifications. If the NEPSE
close is below its 200-session moving average select at most five. Each
slot is 10% of decision wealth. Unfilled slots stay cash.

Keep unchanged selections without resizing. Submit exits at the next open
and retry unfilled sales daily. Wait until the fourth open after the signal
for new entries, after T+2 payout on first-open sales. Size in lots of ten
at the signal close within the slot and 1% of trailing median volume. At
the execution open cap by settled cash and slot after charges. Skip failed
buys. Require a valid ranged day and 100 times order size in daily volume,
with a 1,000-share floor. These retrospective fill proxies cannot establish
opening depth. Mark at latest close, carry suspensions, value any final
unsold position at zero and disclose it. No future fills filter selections.

## Costs and diagnostics

Use resident individual rates by sale date. Commission by slab before/after
14 May 2024, minimum NPR 10, SEBON 0.015%, NPR 25 per transfer both ways,
NPR 150 per year for the account, 0.2% adverse execution each way, and
positive realized gains taxed after broker and SEBON charges. Use 7.5%/5%
(short/long), 10%/7.5% from 17 July 2026, 5%/3.75% from 22 September 2026.
Long means over 365 calendar days. No offset for losses. Stress uses 0.5%
each way and 10% on all positive gains. Cash funding via free bank transfer.

Price-only comparison. No cash dividends on either side. Credit only bonus
shares supported by a dated closure and a matching reference reset within
seven days of it (ratio within 0.5 percentage point). Floor to whole units.
Allow 60 market sessions before sale of the enlarged holding, no rights
subscriptions or guessed merger proceeds. Log all breaks. Separately show
raw shares and optimistic economic continuity using all implied reference
resets as fractional units immediately available. Neither sensitivity can
replace the main result. Show an illustrative index round trip with costs
as a sensitivity only. NEPSE itself has no executable index order.

Record decisions, holdings, daily wealth, cash and unsettled receivables,
fees, simulated fills, annual results and exceptions. Check accounting,
date boundaries and input hashes. No UI changes.
