# Sector ranking, volatility and next-close rises

Research edition using the 17 December 2026 archive and the 18 December Desk close. Open **Planner → V6 → Compare companies**. The sector filter keeps the estimates calculated against the full eligible market. The CSV includes all three rise estimates, sector returns, index state and forecast volatility. The budget test, trade ledger and three-way chart probabilities are unchanged.

## Decision

Use the volatility estimate as context. Keep the sector model experimental. Its top tenth did better than the broad group, but higher slippage erased its average gain. The 2026 result was negative. For finding rises, the existing chart probability outperformed a dedicated binary model at the same selection size. Keep the two horizons separate. A stock can rise before it is possible to enter at the next open.

[Design and later amendment](research/sector_protocol.md) · [Historical results and fitted weights](sector.json) · [Rise comparisons](rise.json)

## How the test works

The [verified Baral vintage](vintage.json) supplies a 2017–26 panel. Training expands each January from 2023. Each model can see only outcomes ending **before** its first decision date, including the extra day needed to enter at the next open. The 2026 model trained through 31 December 2025. The earlier studies already examined this history. The displayed forecast uses a separate final fit on resolved observations through 17 December 2026. The app recomputes current features on later snapshots without refitting the archived research weights.

I used the existing [V6 data and transaction conventions](v6model.md), including 21 comparable bars, a 0.02 percentage point continuity tolerance and the snapshot company directory. Rankings precede future eligibility checks. Ties use symbol order. Each date has equal total weight. The 95% intervals use 2,000 circular resamples with blocks of 40 observations in date order. Within regime summaries these are successive dates in that group. Intervals omit parameter search and revision uncertainty. The folds follow [rolling forecast origin evaluation](https://otexts.com/fpptr/tscv.html).

## 1. Sector ranking and costs

The model estimates the net return of a 100-share position bought at the next recorded open and sold at the open 20 sessions later. It applies 0.2% adverse slippage each way, the Desk's rounded commissions, levy and fixed charges, and a 10% assumption on positive gross gains. Stress uses 0.5% slippage each way. These are simulation assumptions. The study excludes dividends. Future trades need 21 linked price changes, nonzero ranges and at least 1,000 shares traded on both fill days. Full-day volume cannot establish an executable open.

The model starts at zero market drift less estimated round-trip costs and an allowance for tax on positive gains under a symmetric normal approximation. A ridge regression with penalty 35 estimates each share's return relative to same-date peers after subtracting that starting estimate. The adjustment averages to zero across all eligible shares each day. That constraint avoids extrapolating a market rally but can underestimate broad gains or losses.

Inputs include trailing returns, pressure relative to average traded price, volume, downside and chart ranks. Sector inputs include 5- and 20-session medians, share of peers rising, stock return relative to its sector and position within the sector. Additional terms interact trend with sector and relative strength, and volatility with momentum and individual risk. A smaller model omits these sector and regime terms. It uses the same targets, cutoffs and cost assumptions.

| Top tenth by score, except last row | Scored / selected | Mean net | Stress net | Profitable |
|---|---:|---:|---:|---:|
| Sector model | 15,699 / 19,990 | +0.15% | −0.43% | 43.67% |
| Without sector and regime terms | 15,553 / 19,990 | +0.28% | −0.30% | 43.46% |
| V6 | 13,169 / 19,990 | −0.30% | −0.87% | 42.77% |
| Sector median 20-session return | 17,818 / 19,990 | −0.09% | −0.66% | 41.41% |
| Individual 20-session return | 17,482 / 19,990 | −0.54% | −1.11% | 39.81% |
| Biggest prior-day declines | 16,421 / 19,990 | −1.40% | −1.97% | 37.39% |
| All eligible shares | 166,800 / 196,242 | −0.78% | −1.35% | 39.10% |

The sector model's mean net interval is **−1.68% to +2.33%**. On 883 paired dates it led V6 by 0.45 percentage points [−0.40, +1.21]. It led the eligible universe by 0.93 points [+0.24, +1.72] and trailed the smaller model by 0.13 points [−0.70, +0.42]. Absolute forecast error was 7.24 points versus V6's 7.36. The increment from including sectors and regimes remains uncertain.

| Origin year | Sector model | Higher slippage | V6 | Volatility forecast MAE | Trailing volatility MAE |
|---|---:|---:|---:|---:|---:|
| 2023 | +0.88% | +0.30% | +0.51% | 0.261% | 0.306% |
| 2024 | +3.95% | +3.36% | +5.19% | 0.424% | 0.543% |
| 2025 | −1.92% | −2.48% | −2.89% | 0.360% | 0.389% |
| 2026 through last mature position | −2.77% | −3.33% | −4.68% | 0.378% | 0.384% |

**Missing exits and portfolio sensitivity.** The headline omits 4,291 unscored selections. Assigning zero to every missing position gives +0.38% per cohort. Assigning −10% gives −1.83%. These are sensitivity scenarios, not bounds. Results can improve under a zero assumption because missing positions were concentrated on particular dates. No substitute names were inserted.

For each of 20 possible start offsets, I stepped forward 20 sessions per rebalance and assigned equal weights with missing positions treated as cash. Fifteen offsets had positive mean returns, ranging across all offsets from −0.43% to +0.97%. Median maximum drawdown was **40.66%**, measured only at rebalance points. Median one-way turnover was 81.55%, using half the sum of absolute target weight changes. The portfolio exercise normalizes 100-share trade returns to equal weights. It ignores capital limits, weight drift and settlement delays. Overlapping offsets share history and do not constitute independent trials.

## 2. Market regime and volatility

Trend is rising when the index exceeds its level 20 sessions ago. Elevated volatility means the trailing 20-session root mean square (RMS) log return exceeds its 60-session counterpart. These states use prices through the decision close. The numerical forecast uses standardized trailing 5-, 20- and 60-session RMS inputs and a ridge regression with penalty 20, floored at zero. The target is RMS daily index movement across the next 20 sessions. This adapts the multi-horizon idea in [Corsi's volatility research](https://statmath.wu.ac.at/~hauser/LVs/FinEtricsQF/References/Corsi2009JFinEtrics_LMmodelRealizedVola.pdf) to available daily closes.

Across 885 origins, mean absolute error fell from 0.407% to 0.356% in daily volatility units, a relative reduction of **12.6%**. The paired improvement interval was 0.006 to 0.094 percentage points. RMSE fell from 0.532% to 0.444%. Mean predicted volatility was 1.188% versus 1.111% observed. Improvement was smallest in 2026.

| Decision state | Net origins | Sector top tenth | V6 top tenth | Volatility MAE, model / trailing |
|---|---:|---:|---:|---:|
| Non-rising, elevated | 135 | −2.62% | −3.18% | 0.421% / 0.538% |
| Non-rising, normal | 292 | +1.59% | +1.82% | 0.332% / 0.410% |
| Rising, elevated | 250 | −0.02% | −1.62% | 0.380% / 0.437% |
| Rising, normal | 207 | +0.10% | +0.15% | 0.317% / 0.281% |

Treat those differences as descriptive. The regime split was not a tested rule for entering or avoiding trades.

## 3. Finding rising stocks

The dedicated model uses binary logistic regression with C = 0.15. Inputs include 56 price, pressure, sector and market features, standardized using training data only. A rise means a higher close on the very next index date. Unchanged prices count as non-rises. Across 904 dates and 200,923 comparable outcomes, the top fifth rose 51.89% of the time, versus 47.41% for prior-day losers. The paired advantage was 4.48 points [3.89, 5.09]. Binary Brier loss was 0.2433 versus 0.2467 for historical frequency. Historical frequency supplies a probability benchmark but cannot order stocks on a date.

From 13 July through 18 December 2026 the original chart model led the dedicated model at equal selection size. The chart top fifth averaged 56.54% precision, versus 52.56% for the dedicated model. The latter's daily precision difference was −3.97 points [−5.10, −2.87]. The original chart probabilities remain the sorting key for **Rise chance**.

### Recalibration and selection size

After seeing the first comparison, I tested a second logistic regression using the chart probabilities learned on earlier data. Inputs include the day's average log odds of rising, each stock's deviation, probability of a flat close and 20 additional market and stock features. Each year's test uses the preceding years' 100-session windows. The final fit used 114,706 resolved predictions across 700 dates from 2019–25. I scored the recent window separately using its stored probabilities. The estimates are conditional on a comparable next close.

In four earlier windows from 2022–25, recalibration improved average Brier error from 0.24736 to 0.24333. The interval for the improvement included zero. In the recent window the direction reversed, with error of 0.23455 versus the original 0.23246. Mean recalibrated probability was close to the overall rise rate, but that did not ensure better individual forecasts.

| Method on the recent 100 dates | Selected | Scored | Rises found | Precision | Share of rises found |
|---|---:|---:|---:|---:|---:|
| Original three-way label is up | 4,176 | 4,166 | 2,506 | 60.15% | 22.50% |
| Separate classifier, same daily counts | 4,176 | 4,162 | 2,380 | 57.18% | 21.37% |
| Recalibrated, same daily counts | 4,176 | 4,165 | 2,478 | 59.50% | 22.25% |
| Original chart top fifth | 5,348 | 5,337 | 3,015 | 56.49% | 27.07% |
| Recalibrated top fifth | 5,348 | 5,336 | 2,990 | 56.03% | 26.84% |

This table pools 11,139 rises across stocks. Above, precision and recall average dates equally. Selecting the highest fifth instead of using the largest class probability found 509 more rises overall, with 1,172 additional selections and 3.66 percentage points lower precision. The sets can differ on any individual date. Neither alternative classifier beat the old labels at matched coverage. The new filter selects the top fifth of all eligible shares by original rise probability, rounding up and breaking ties by symbol. A sector filter then narrows those results. Missing outcomes are excluded from scores without replacements.

## Rebuild

Run from the project root with the existing Python requirements and Node. The optional archive argument points to a local copy of the [pinned ZIP](https://codeload.github.com/binayabaral/nepal-market-data/zip/0430bf42ea16e0cfb3b4011a06518963fc80ce5b). Omit it to download and verify the archive. Both studies must use the same Desk chart snapshot. Only rebuild the research files for the original dated edition. The normal app build uses the saved weights.

~~~powershell
python -B -m forecast.sector_study --archive .venv/desk-dec17.zip
python -B -m forecast.rise_study --archive .venv/desk-dec17.zip
python -B -m unittest forecast.test_sector
python -B build.py
node desk/test_six.js --built
~~~

The app does not issue separate prospective records for these experiments. Historical probabilities can change on later data revisions. Survival, sector reclassification, missing observations and simulated costs limit the results.
