# NEPSE three-outcome study 02

Recorded before fitting this model family. The team previously analyzed the same historical archives with other methods. This is a retrospective, exploratory comparison. There was no prospective registration and prior experience may have affected design choices.

## Forecast time and target

At the close of each date in the supplied NEPSE index calendar, estimate the probabilities that one ordinary share closes lower, unchanged or higher on the very next index date, conditional on a comparable observed close. Never move the target to that share's next trade. An absent or inconsistent next price cannot be scored. Keep its forecast. The latest available index date receives forecasts without labels.

Use at most the last 360 index dates in the dated chart snapshot and require at least 300. Restrict the directory to the listed ordinary shares already present in the input. Require 21 consecutive usable price bars including the origin. Positive open, high, low, close, quantity and turnover, open and close inside the range, and finite reported percentage change are required. For the 20 links, require the difference between the raw close change in percent and reported percentage change to be at most 0.02 percentage point. Apply the same validity and link rules to the outcome. This detects some adjustments but cannot identify every corporate action. Assume all origin bars were available after the close. Actual publication times, membership history and historical data revisions are unknown. A snapshot created later can reflect survivorship, reclassification and backfill.

## Predictors and models

Use only dated OHLC, share volume, turnover and index observations at or before the origin, and the snapshot's sector mapping. Ignore quote, statement and file-update data. Market and sector context comprise equal-weight breadth, flat share, return, dispersion and group size among eligible shares. Include index momentum and volatility. Company inputs add short and medium momentum, same-day gaps and candle location, moving averages, realized volatility and downside, 14-change relative strength, ranges, trading activity and relative returns. Use returns and scaled features, without symbol codes.

1. The frequency control uses expanding date-weighted class frequencies and one pseudo-observation per class.
2. The shared control uses market, sector and index predictors in a standardized multinomial logistic regression. The company logistic model adds individual predictors. Fit scalers only on training rows. Use L2 regularization with C = 1 on weights summing to 1 per training date.
3. Fit multiclass histogram gradient boosting on the full predictors. Fix 65 iterations, learning rate 0.05, nine leaves, maximum depth four, 250 observations per leaf, L2 penalty 20 and 96 bins. Disable early stopping and random validation. Normalize daily weights to mean row weight one for tree fitting. Use seed 20261216.
4. The exported model gives equal weights to the company logistic and boosted probabilities. On a separate preceding 40-target-date calibration block, shrink this average toward the frequency control. Select the blend coefficient multiplying the average from 0, 0.25, 0.5, 0.75 or 1 by lowest mean date-weighted three-class Brier loss, preferring greater shrinkage in ties. Hold the chosen coefficient fixed in the entire later comparison and latest forecast. Calibration here means choosing one blend strength. It does not establish future probability reliability.

## Timing

Initialize with the earlier observations. Fit at the origin preceding the 40 calibration targets, using only labels with target dates no later than that origin. Freeze the fit for those 40 dates. Reserve the last 100 fully dated target sessions for chronological evaluation in five successive 20-session blocks. Refit on expanding resolved history before each block, including calibration and any earlier evaluation outcomes already known. Keep the recipe fixed. The final post-close fit uses outcomes available by the snapshot end and predicts the next, as yet unknown, outcome. No random splits, future price filling, outcome-based selection of forecast rows or model changes in response to later scores.

## Evaluation

Compare the exported model with both frequency and shared controls. Record every issued case, availability and unresolved reasons. Average per-share losses within each target date, then average dates equally. Three-class Brier is the sum of squared probability errors, range 0–2. A move-only diagnostic uses squared error of p(up)/(p(up)+p(down)) when the close actually changes. Report log loss, exact maximum-probability three-way accuracy, pooled ten-bin calibration and results by 20-session index return at origin (below −3%, above +3%, otherwise middle). These secondary diagnostics are exploratory.

Use paired control loss minus ensemble loss. Estimate 95% percentile intervals with 3,000 circular resamples of blocks of 10 dates, plus 5 and 20 as checks. Count an advantage as supported here only if lower limits exceed zero against both controls on both losses at every block length. Blocks preserve dependence within each market day and some serial dependence. With only 100 dates, regime shifts and sparse observations make intervals approximate. Scores cannot establish performance for a particular share or financial gains. Do not pool forecast accuracy with historical screen returns.

Methodological references include [Hyndman and Athanasopoulos (2021), rolling origins](https://otexts.com/fpp3/toolbox.html#sec-tscv), [Gneiting and Raftery (2007), categorical proper scores](https://doi.org/10.1198/016214506000001437) and [Künsch (1989), resampling stationary observations](https://doi.org/10.1214/aos/1176347265).
