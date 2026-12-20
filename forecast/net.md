# After-cost simulations at three horizons

## Design recorded before fitting

This is a separate retrospective experiment using the same dated NEPSE snapshot as the next-close study. The archive and several previous comparisons were already familiar. There is no registration or independently timestamped holdout. No output authorizes orders or establishes executable prices.

**Question.** Given observations through a particular close and a later comparable, liquid path, what is the estimated probability of a positive net result and the mean net return for a simulated ten-share position? A positive next close can coexist with a loss in this experiment because of the entry price, costs and holding period.

* Use the same 21 valid bars, origin cohort and 38 predictors as the next-close study. Require the same chronology and 0.02-percentage-point continuity check. Add the fraction lost on a hypothetical unchanged-price round trip at the origin close. The fixed per-transfer cost has a larger impact on low-priced positions. Use no later prices, availability or liquidity in inputs.
* Set the hypothetical purchase at the next index date's raw open. Set the sale at the open 3, 5 or 10 index dates **after entry**. For example, a signal at date number 50 implies a purchase at 51 and a three-session exit at 54. Each label is known only after observing that exit day's entire bar. Retain all origin forecasts, including unresolved and missing cases. Only score a complete path with an unbroken link on every date through the exit, an opening and close inside the daily range, and at least 1,000 shares of total daily volume with high above low on both fill dates. Limit this extra liquidity filter to the fill dates. Label the right-censored tail pending before considering exclusions. These full-day screens select observations retrospectively. They cannot establish that a hypothetical order could have filled at the open.
* Use ten shares throughout. Increase the purchase price 0.2% and reduce the sale price 0.2%. On each side use the broker bracket, NPR 10 broker minimum, 0.015% charge and NPR 25 transfer fee from the sandbox. Apply its assumed 10% tax on the positive difference between sale gross and the purchase's per-share gross basis times quantity. Round amounts to paisa in the same sequence as the sandbox. Divide net cash profit by initial cash outlay including fees. Exactly zero is a nonpositive outcome. Fees and taxes are constant scenario assumptions across the sample.
* Evaluate the last 101 origins in five 20-date blocks followed by a latest one-date fit. Each expanding fit includes only labels whose exit date is at or before the block's first origin. Update the fit once per block. No threshold or parameter is tuned on later observations. Earlier matured labels can be included in later fits.
* Fit each horizon separately. Use equal total training weight per date. The reference probabilities and returns are the expanding mean of daily positive fractions and mean of daily returns respectively. Candidate probabilities blend the reference (35%), standardized L2 logistic regression (40%, C = 0.05) and histogram gradient boosting (25%). Mean return estimates blend the reference (40%), standardized ridge regression (35%, alpha = 100) and histogram gradient boosting (25%). The linear models use weights summing to one per date. The trees use the same relative weights normalized to a mean of one per row, 40 iterations at learning rate 0.04, seven leaves, depth three, minimum leaf count 300, L2 penalty 50, 64 bins and no early stopping. Use seed 20261217.
* Primary diagnostics are binary Brier loss for positive net results and mean squared error for mean returns. Also report root mean squared and mean absolute errors. Average across names within each origin and then across origins. Report the paired difference of reference loss minus candidate loss with a 95% circular block bootstrap interval, 3,000 replicates, main block of 20 origins, sensitivity at 10 and 30. Keep dates together because shares co-move and adjacent hypothetical holdings overlap. Count-weighted ten-bin reliability is descriptive. Multiple horizons, the short clock, earlier source exploration, survivorship, later revisions and structural breaks limit these comparisons. Do not add overlapping hypothetical returns or present them as portfolio performance.

## Results on the 17 December 2026 snapshot

**The models estimated probabilities a little more accurately than the simple historical average at three and five sessions. The ten-session advantage is uncertain.** All three models overestimated the overall frequency of positive results. Average simulated outcomes were negative at all three horizons. The models describe individual hypothetical positions and do not establish an advantage from selecting any particular share.

Dates in the table are signal dates. All start on 9 July 2026. The last observed exit bar is 17 December. The archive contains 26,769 eligible origin-share pairs over 101 dates per horizon, including 259 at the latest close. No later result is assigned to those latest estimates.

| Sessions held | Last scored signal | Dates | Scored | Excluded | Pending | Scored among mature |
|---|---|---:|---:|---:|---:|---:|
| 3 | 11 Dec | 97 | 21,992 | 3,737 | 1,040 | 85.48% |
| 5 | 9 Dec | 95 | 21,429 | 3,775 | 1,565 | 85.02% |
| 10 | 2 Dec | 90 | 20,074 | 3,809 | 2,886 | 84.05% |

Almost all mature exclusions arose from low volume on either fill date. One thin date can exclude multiple overlapping windows. Outcomes for excluded cases are unknown. Assigning zero to them or scoring only a company's next available trade would answer a different question.

| Sessions held | Average estimated chance of a gain | Observed positive fraction | Model mean return | Observed mean return | Model / reference RMSE |
|---|---:|---:|---:|---:|---:|
| 3 | 19.44% | 17.32% | −2.51% | −2.60% | 3.53% / 3.55% |
| 5 | 22.34% | 19.95% | −2.66% | −2.77% | 4.13% / 4.18% |
| 10 | 26.17% | 22.80% | −2.91% | −3.36% | 5.34% / 5.43% |

RMSE is the square root of average squared error in the individual return estimates. Both the probability of a positive result and the mean cash return are useful because occasional large changes can have a disproportionate effect on the average. They are fitted independently. Small differences around zero should be read in light of the historical errors.

| Sessions | Model Brier | Reference Brier | Reduction | 95% paired interval for reduction |
|---|---:|---:|---:|---:|
| 3 | 0.14218 | 0.14449 | 0.00231 | 0.00133 to 0.00332 |
| 5 | 0.15837 | 0.16166 | 0.00329 | 0.00115 to 0.00569 |
| 10 | 0.17327 | 0.17861 | 0.00535 | −0.00119 to 0.01125 |

Lower Brier loss means the estimated probability was closer to the eventual zero-or-one outcome. Compare each horizon to its own reference because the prevalence of gains changes with the horizon. The intervals overlap zero at ten sessions under all three block lengths. The daily samples contain few effectively independent 20-day blocks. Intervals are approximate and were not adjusted for testing several hypotheses.

The initial design section was written before the fitting run and these results were added afterward. The earlier chart analysis used the same archive. Overlapping holdings, a later company list, missing prices, retrospective liquidity filters, fixed costs and assumed opening fills limit generalization. A single opening print or a large daily volume cannot establish that a given order would have filled. These estimates neither model a custom budget nor include financing, dividends, reinvestment, actual settlement delays or dynamic exits.

## Reproduce

Use the parent kit dependencies and the matching local snapshot. Run from the kit root.

```sh
python -B forecast/net.py --input desk/market.json --output forecast/net.json
python -B forecast/test_net.py -v
```

With no flags the trainer resolves the same paths relative to the script. No network access is needed. The optional JavaScript cross-check requires Node. Six checks cover input hashes, chronology and exact origin cohorts, benchmark arithmetic, liquidity gates, fee rounding, independent re-scoring and a refit with future prices removed. On the saved snapshot, the Python cash flows agreed with the sandbox's own `Paper.estimate` for all 63,495 resolved comparisons and 12 additional fee-boundary examples.

`predictions[origin][symbol][horizon]` stores two decimal fractions in order, probability of a strictly positive net result and predicted mean net return. Both estimates are conditional on the complete path and liquidity checks above. A missing symbol indicates an ineligible origin. `report[horizon]` records coverage, first-failure counts, model and baseline scores, mean differences, intervals, reliability bins and individual fitting cutoffs. Means in the main report weight dates equally. Calibration bins pool positions. `asof` is a daily close date. Check `input_sha256` before using a forecast with another chart snapshot.

The timing follows [Hyndman and Athanasopoulos on rolling forecast origins](https://otexts.com/fpp3/toolbox.html#sec-tscv). The binary Brier and squared-error comparisons use the proper scoring principles described by [Gneiting and Raftery (2007)](https://doi.org/10.1198/016214506000001437). The simulation's cost assumptions follow the parent kit's [paper-account code](../desk/paper.js), [fee implementation](../desk/engine.js) and [source notes](../desk/evidence.md).
