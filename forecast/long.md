# Longer NEPSE horizons

## Design set before evaluation

This retrospective extension uses the pinned Binaya Baral history matching the dated Desk snapshot. Retain index dates from 1 January 2017 up to the snapshot. Use the ordinary-share directory in that snapshot even for historical dates, a survivorship limitation. The earlier price studies had already explored some of this archive.

A forecast conditional on a comparable future close describes **down, flat or up** from the decision close through 5, 20, 60, 120 or 240 subsequent index dates. A separate scenario sample describes **raw price returns from the next opening price to an open that many index sessions later**. Each horizon uses its own denominator. Neither target includes dividends or assumes a known future opening price.

Require 21 consecutive valid bars at the decision. Follow the Desk's price checks, including the 0.02 percentage-point tolerance for reported daily change. Break the path at any missing, inconsistent or duplicate record. A return requires the entire path through the exit and both fill dates to have at least 1,000 shares of daily volume and high above low. These full-day checks are retrospective selection conditions. They cannot prove the opening price was attainable. Preserve a prediction independent of whether the future path will pass.

Group historical cases by three conditions known at the origin. Was the 20-session index change positive? Did the share outperform the index over those dates? Was the share's 20-session return volatility above the same day's eligible cross-sectional median? Use the exact group if it contains at least 200 resolved historical observations across at least 30 dates. Otherwise pool all groups. Use no estimate when the pool has fewer than 30 dates. Share-date observations in a group carry equal weight and overlap heavily. Add one pseudo-count to each direction class. For open returns take 51 empirical midpoint quantiles, at probabilities (i+0.5)/51. These are equally weighted representative scenarios. They omit extreme tails.

Hold out origins from January 2023 onward. Refit each January on resolved earlier outcomes with target dates strictly before the first origin of that year. Freeze each reference distribution for that year. Use all matured cases through the current close for the final snapshot alone. Compare against a pooled historical baseline under identical cutoffs. No retuning on held-out scores. Score comparable outcomes with equal weight per target date. Report direction accuracy, three-class Brier loss, pooled rise calibration and paired circular percentile intervals for loss improvements, with 2,000 resamples of max(20,h) consecutive dates. Short histories and very long, overlapping horizons can make those intervals unreliable. Do not use these intervals as proof of future performance.

For the separate ten-share net check, use actual archived entry and exit opens, 0.2% adverse slippage on each side, bracketed broker commission, transfer and transaction charges and 10% of positive gross gains, rounded as in the sandbox. For the ex-ante net probability only, approximate the unknown entry by the decision close and transform the 51 gross return scenarios with the same costs. The pooled baseline uses the same approximation. Never use the actual next opening price to predict the result.

## What the comparison found

**The grouped direction estimates had worse probability scores than the simple pooled reference at all five horizons.** Higher classification accuracy in some rows coexisted with worse probability estimates. The intervals for the 5- and 20-session score differences crossed zero. The grouped probabilities performed worse at 60, 120 and 240 sessions under this comparison. These figures cannot establish a reliable advantage for a particular share.

The [pinned archive](https://github.com/binayabaral/nepal-market-data/tree/0430bf42ea16e0cfb3b4011a06518963fc80ce5b) contains 2,285 index dates from 1 January 2017 through 17 December 2026 in the chosen range. The latest snapshot has 259 eligible symbols. The later historical comparison starts on 1 January 2023. Each annual fit uses only outcomes resolved before the new year's first forecast. Forecasts for the latest date use all resolved records including the last observed day.

| Sessions | Scored directions | Eligible dates scored | Accuracy | Pooled accuracy | Brier | Pooled Brier |
|---|---:|---:|---:|---:|---:|---:|
| 5 | 197,510 | 900 | 54.56% | 54.94% | 0.50589 | 0.50487 |
| 20 | 185,189 | 885 | 50.91% | 54.89% | 0.50771 | 0.50375 |
| 60 | 156,051 | 845 | 44.11% | 40.17% | 0.52627 | 0.51411 |
| 120 | 118,720 | 785 | 43.27% | 35.96% | 0.57298 | 0.54702 |
| 240 | 71,918 | 665 | 38.97% | 29.13% | 0.62183 | 0.57116 |

| Sessions | Ten-share simulations scored / mature | Positive after costs | Mean net outcome | Net Brier | Pooled net Brier |
|---|---:|---:|---:|---:|---:|
| 5 | 177,750 / 200,224 | 26.74% | −2.27% | 0.19602 | 0.19649 |
| 20 | 166,800 / 196,242 | 33.74% | −1.91% | 0.23030 | 0.22859 |
| 60 | 141,478 / 185,686 | 40.11% | −0.19% | 0.25756 | 0.25008 |
| 120 | 109,012 / 169,714 | 45.22% | +3.18% | 0.28749 | 0.27248 |
| 240 | 66,483 / 142,511 | 53.44% | +13.41% | 0.31265 | 0.28636 |

The after-cost figures summarize every scorable historical window, including overlapping hypothetical positions. They are neither returns from a selection strategy nor estimates for a particular budget. At 240 sessions fewer than half of the mature hypothetical trades were scorable. This conditioning can materially bias results, especially if omitted adjustments, suspensions or delistings coincide with unusual changes. Only a few nonoverlapping long intervals fit in the evaluation period. Applying a later directory to earlier dates also excludes former constituents. No future observation is required to qualify the forecast origin, but its eventual score depends on future availability.

## Reproduce

Use the kit dependencies. The default command downloads the exact original ZIP specified by the chart snapshot into memory and checks its SHA-256. Supply `--archive /path/to/market.zip` for an offline run with that exact file. A different snapshot changes the date, archive hash and results.

```sh
python -B forecast/long.py --input desk/market.json --output forecast/long.json
python -B forecast/test_long.py -v
```

Each symbol and horizon has `direction` in down, flat, up order and `returns` as 51 sorted decimal returns before any charges. `n` and `days` count matched historical opening paths and distinct origin dates. `n_direction` and `direction_days` cover the close target. `pooled` and `direction_pooled` flag fallback to the full historical pool. The close and opening distributions are separate, without a one-to-one mapping. A representative return of 0.05 means a 5% gross rise relative to that scenario's assumed entry. To evaluate a virtual quantity, apply the sandbox's charges separately to each simulated sale using the same assumed starting price. A change in quantity alters fixed cost per share.

The report's intervals are for pooled loss minus grouped loss. Positive would favor grouping. Its calibration entries compare modeled and observed rise frequencies in bins across share-date cases. All annual cutoffs are recorded. The study uses [rolling-origin evaluation](https://otexts.com/fpp3/toolbox.html#sec-tscv) and [proper probability scoring](https://doi.org/10.1198/016214506000001437).
