# Single-share price scenarios

A scenario run starts from the supplied reference price. It simulates 2,048 possible price paths over 1–250 market sessions. Day zero is always the exact starting price. The three lines at each later session are the 10th, 50th and 90th percentiles. The fourth value is the arithmetic mean. The middle 80% band describes the simulation at one date. A path can cross it earlier or later. Real-world coverage has not been validated.

## Assumptions

The engine uses the selected company's supplied daily bars. It forms overlapping five-return blocks and samples whole blocks with replacement. Consecutive returns within a block preserve short-run dependence. Blocks never wrap from the last historical date to the first. There is no attempt to predict the timing of news, suspensions, dividends or corporate actions.

A gap in index dates, a flagged break, invalid price data, a change over 20% in absolute value or a discrepancy above 0.02 percentage point between raw and reported change interrupts a block. The 20% check is a defensive data filter. Price continuity is a proxy and can miss adjustments. Earlier intact blocks can be sampled across distinct periods. Each retained run must contain at least five consecutive usable changes, and all retained runs together must contain at least 20 changes.

To avoid extrapolating a recent rally or decline, each within-block cumulative price ratio is divided by the average ratio at the same offset across all available blocks. A uniformly selected block therefore has an expected multiplier of one at every offset. Independent resampling leaves the expected price equal to the starting price. The finite simulation mean will differ slightly and the median can drift. This assumption may be wrong over extended periods. The model represents past variation, without a learned view on future price direction.

The deterministic seed uses the normalized symbol and historical block ratios. The same inputs reproduce the same results. Extending the horizon preserves the earlier distributions. The scenario engine does not obtain later outcomes or change the original projection. Comparing to subsequent observed closes requires saving the original inputs and output and matching future market dates separately.

## Interface and verification

Load `future.js` in the browser or use `require('./future.js')` in Node. Call `Future.run({bars,price,days,symbol})` with chronological bars from `Engine.calc` restricted to data available at the decision time. The result contains `points` from zero through the requested horizon, `prices` sorted terminal levels, `paths` and `n`, the distinct usable return count. Each point contains `lo`, `mid`, `hi` and `mean` in the starting price's currency. Positions, taxes, slippage and account balances are separate calculations.

Run `node test_future.js` offline. The checks cover deterministic output, matching prefixes, zero variation, isolated gaps and suspected adjustments, input validation, nonmutation, terminal arithmetic, browser execution and Node exports.
