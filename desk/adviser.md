# Personal adviser in Analysis

Select a company and set limits for one new purchase. Exclude money needed for bills,
debt payments, reserves and other positions. The adviser uses the same three limits
when you switch companies. It keeps them in tab session storage if available.
Clear them in **My limits**. No orders or portfolio changes are made.

**Yes** gives the shortest tested holding period that passes, counted in market
sessions from a hypothetical next-open purchase. **No** means skip a new purchase
for the periods tested. **No for now** means essential inputs are unavailable.
Both negative answers show **0 days** and say nothing about selling existing shares.
**Test saved close** explicitly evaluates a dated historical snapshot when the app
detects stale prices. Choose **Back to today** to stop that simulation.

## How a decision is made

1. Require 21 linked daily bars and company information matched to that snapshot.
   Pause for a price adjustment, trading status, merger, acquisition or rights notice.
   Require a filing from the preceding 120 days, positive reported EPS and a sector
   financial score of at least 50. These checks cannot establish fair value.
2. Test periods in ascending order through the selected maximum. Size is fixed by
   each study. Require no more than 1% of median volume over 20 sessions. Estimate
   entry at the close with the paper account's fees and 0.5% adverse slippage.
   Both purchase cost and stress loss must fit. Stress includes exit costs after a
   10% price drop. A worse tenth percentile scenario increases the loss estimate.
   Actual losses can be larger, including a loss of the entire purchase.
3. At 3, 5 and 10 sessions, require the [ten-share model](../forecast/net.md)
   to give at least 55% estimated probability of profit and over 0.6% net return.
   At 20 sessions require at least 50% from the [100-share model](../forecast/v6model.md)
   and over 0.6% net from both it and the [sector model](../forecast/sector.md).
   The 0.6 percentage point buffer approximates an additional 0.3 points of slippage
   each way. These probabilities still assume ordinary model costs.
4. For 60, 120 and 240 sessions use the 20-session market direction, relative
   strength and volatility group at the selected close. Reprice ten shares under
   51 historical open-to-open scenarios with 0.5% slippage each way. Require positive
   average net return and profit in at least 55% of scenarios. Require 200 completed
   cases on 30 dates in the group. Rebuild the frozen tables from the original
   vintage archive with `python -m forecast.adviser --archive PATH`.

## Limits of the evidence

The thresholds and choice of shortest period are experimental planning rules.
This combined screen has no demonstrated profitability. The [long study](../forecast/long.md)
found worse grouped direction scores than the pooled benchmark. The frozen scenarios
through 17 December 2026 overlap and exclude incomplete paths, dividends and
extreme tails. A company can share a scenario distribution with many others.
Actual opening prices, fill availability, charges and settlement may differ.
Recheck at entry. A passing result covers one purchase at a time and cannot
assess household obligations or combined portfolio exposure.
