# NEPSE Desk | Research handoff for a personal financial adviser

> **Archived research brief.** The assignment below predates the [closing decision](RESEARCH.md). The [final experiment](forecast/research/final/README.md) is complete. The questions and proposed work are preserved as part of the research history.

27 December 2026 · Nepal Stock Exchange · Nepalese rupees (NPR) · Research only

## Assignment for the next researcher or AI

> Investigate how a personal financial adviser for a Nepal-based investor should decide **whether to buy a particular share and how long to hold it**. Challenge the evidence below, especially whether an opportunity remains after the investor can actually enter. Prioritize Nepal-specific evidence and explain what would change your conclusion.

This file supplies the project background, historical findings, methods, sources and open questions. No access to earlier conversations is needed. The main market snapshots end on 17 and 18 December 2026. The findings come from earlier project studies. This handoff does not independently reproduce them, refresh prices or certify current law.

**Please return five things.**

1. **An independent verdict.** Which decisions can be supported by the evidence? Which claims are overstated? What could cause financial harm?
2. **An evidence update.** Find missing or newer Nepal research, issuer disclosures, rules and data. Report publication date, observation period, target, baseline, validation method and limitations. Link primary sources and flag abstract-only reviews and conflicting findings.
3. **An adviser decision method.** Describe how to choose between investing, waiting, reducing an existing holding or using the money elsewhere. Specify how to choose a holding period, size the order and review the decision. Show one favorable case and one rejection with explicitly fictional finances.
4. **One decisive experiment.** Specify a primary comparison, capital and execution assumptions, a locked evaluation period, a minimum economically meaningful improvement and a failure criterion. State which new data would make this possible.
5. **Three research priorities.** Rank by likely benefit, evidence quality, feasibility and cost. Name at least one idea to abandon or defer and explain why.

Keep the work research-only. Do not assume access to a brokerage account, current market data or personal finances. Separate published claims, prior project observations, new measurements and hypotheses. State what could not be checked. Do not fabricate tests or give live tips from these historical snapshots.

### Intended investor experience

The investor wants detailed work behind a simple conclusion. For a specific new-money decision, end with two lines. Choose one answer and one duration.

> **Should I invest?** [Yes / No]
>
> **For how long?** [Specific holding period / 0 days]

Use “No for now” and “0 days” if critical information is missing. For a Yes, specify trading sessions or calendar time. Distinguish the entry deadline from the holding period. A No applies to fresh money. It does not tell a current holder to sell. Preserve reasoning, limits and review triggers separately. The research report should provide the full analysis.

## 1. Findings to challenge first

| Decision | Prior evidence | What is unresolved |
|---|---|---|
| Forecast index direction | In 255 later sessions, chart XGBoost achieved 51.76% versus 52.94% for repeating yesterday's sign. | A published 65.15% result had target leakage. Can any improvement survive a new period? |
| Identify rising shares | The chart's highest fifth found 509 more rises with 1,172 more selections than the original labels. Precision fell from 60.15% to 56.49%. | Can a model improve detection at equal selection size? |
| Enter at a feasible price | About 71% of the top-to-bottom return difference arose before the next open. | What remains after costs, tax, slippage and missed fills? |
| Pick stocks for 20 sessions | The sector model's top tenth averaged +0.15% net, −0.43% under stress and −2.77% in the 2026 segment. | Is there a robust advantage over simpler rules? |
| Estimate risk | Volatility forecast mean absolute error fell 12.6% against trailing volatility. | Would using this estimate reduce drawdowns or goal shortfalls? |
| Determine holding period | Longer horizons have fewer independent observations and many missing exits. | No validated rule selects an optimal duration for a particular household and share. |

**Current system.** NEPSE Desk V6 supports research and simulated decisions. An equal blend of logistic regression and boosted trees uses 65 market, sector, price, volume and chart features to estimate the probability of a lower, unchanged or higher next close. The V6 planner evaluates hypothetical 100-share positions from the next open to the open 20 sessions later. A separate sector model, rise classifiers and an index volatility forecast were tested. The older V5 planner considers other sizes and horizons. Public notices and financial scores provide dated context. There is no live order connection.

V6's budget checks consider cash, reserves, loss on a 10% price drop, volume and flagged events. It assesses individual purchases separately. Combining rows can overspend cash or create concentration. Household financial planning, portfolio-wide allocation and validated holding-period selection remain research goals.

**Reading guide.** Sections 2–4 contain empirical results. Section 5 covers personal advice and a worked example. Section 6 reviews 13 Nepal studies and six international studies. Section 7 suggests how to test the next proposal. The included historical studies retain the original researchers' perspective. No personal financial data is included.

## 2. Historical evidence on stock forecasting

### Three different prediction tasks

| Question at today's close | Target | Appropriate comparison |
|---|---|---|
| Which way will the index move? | Sign of the next change in log index level | Historical majority and yesterday's sign |
| Which stocks are more likely to rise? | Down, unchanged or up at the next index close, conditional on a comparable price | Historical class frequencies, simple rankings and the previous blend |
| Can a position earn a net profit? | Return from a possible entry to a later exit, including costs and missing exits | Same-date alternatives with identical execution assumptions |

A model can do well on one question and poorly on another. A high score for predicted closing **levels** is especially easy to misread. Copying the prior close gives a price R² of 0.9938 on the published test dates, without predicting a single change.

### Why the published score changes

[Malla et al. (2026)](https://arxiv.org/pdf/2601.08896) report 65.15% directional accuracy for expanding-window XGBoost with 20 return lags. I checked the [archived predictions](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/results/nepse_xgboost_final/predictions/forecast_expanding_lag20.csv) against the [processed data](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/results/nepse_xgboost_final/processed/nepse_processed_lag_20.csv). The 1,275 dated forecasts run from **25 February 2020 through 10 November 2025**. The paper describes the test start as approximately mid-2022. I used the dates in the saved files.

**The outcome is present in the inputs.** The released [feature calculation](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/src/nepse_xgboost.py#L74-L91) correctly shifts the individual lags. Its moving mean, standard deviations and RSI include the target close. The [prediction loop](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/src/nepse_xgboost.py#L165-L199) supplies those same-row values to predict the return for that row. In particular,

    realized return today = 10 × mean_10 today − sum(lag_1 through lag_9)

This identity recovered all 1,275 held-out log returns to within 7 × 10⁻¹⁷. The [saved importance table](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/results/nepse_xgboost_final/feature_importance/importance_expanding_lag20.csv) ranks that mean first. An expanding training window does not prevent this form of leakage. The released [Ridge benchmark](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/src/ridge.py#L62-L85) uses only lagged returns, making the original comparison uneven.

**The accuracy formula answers a different question.** The [scoring code](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/src/nepse_xgboost.py#L102-L106) compares the sign of the realized return with the sign of the change between successive predicted returns. A forecast falling from +2% to +1% still predicts a rise. This formula counts it as a decline.

| Check | Correct or error | Interpretation |
|---|---:|---|
| Saved predictions, published formula | 830 / 1,274 = 65.15% | Reproduced. Differencing drops the first prediction. |
| Saved predictions, direct return sign | 851 / 1,275 = 66.75% | Rescoring alone leaves future information in the inputs. |
| Saved predictions, log-return RMSE and MAE | 0.013450 and 0.009814 | Both match the [published metrics](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/results/nepse_xgboost_final/tables/performance_metrics_expanding_lag20.csv). |
| Controlled rerun with same-day indicators | 856 / 1,275 = 67.14% | Deliberately invalid control, used to isolate timing. |
| Controlled rerun with previous-close indicators | 741 / 1,275 = 58.12% | Feasible information cutoff, with the limitations below. |

Only the last two rows hold model, training rows, refit schedule and scoring rule constant. Delaying the rolling inputs by one session reduced apparent accuracy by **9.02 percentage points** with a paired 95% block interval of **7.06 to 10.98**. That estimate applies to this controlled experiment. It does not assign the entire difference between the paper and our result to a single cause.

### Index experiment

Each row forecasts the sign or size of the next daily log return. Market data end at the prior close. The historical-frequency classifier always chose down in these samples. A separate benchmark repeats the last observed sign. For squared error, the benchmark predicts zero return.

| Model | Paper dates, 1,275 | Later Desk dates, 255 | Return RMSE, paper dates | Return RMSE, later dates |
|---|---:|---:|---:|---:|
| Zero change | — | — | 0.015103 | 0.009023 |
| Historical majority | 51.53% | 52.55% | — | — |
| Repeat previous direction | 57.02% | 52.94% | — | — |
| Linear AR(1) | 55.92% | 51.76% | 0.015152 | 0.009074 |
| Ridge, 20 lags | 54.90% | 52.16% | 0.015164 | 0.009187 |
| Ridge, lags and indicators | 55.22% | 51.37% | 0.015152 | 0.009213 |
| Logistic, 20 lags | 55.76% | 52.55% | — | — |
| Logistic, lags and indicators | 54.43% | 47.45% | — | — |
| XGBoost, 20 lags | 57.96% | 53.73% | 0.014843 | 0.009008 |
| XGBoost, lags and indicators | 58.12% | 51.76% | 0.014790 | 0.009020 |

**How much did the indicators help?** They added two correct signs to XGBoost on the paper dates, a difference of +0.16 points with a 95% interval of −0.94 to +1.25. They cost five correct signs on the later dates, −1.96 points with an interval of −4.71 to +0.39. The later lags-only score led the table by two correct days over persistence. Its advantage of +0.78 points has an interval of −3.14 to +4.71. The lags-only comparison was added after reviewing the initial run. No new winner is established.

**Did the result depend on the archive?** The Desk archive includes one extra date in the earlier period. The two feeds have overlapping histories, so agreement is a sensitivity check. A provider change alone is unlikely to explain the full decline in later performance.

| Index source and period | Chart XGBoost | Repeat | Difference in points, 95% interval |
|---|---:|---:|---:|
| Paper, 25 Feb 2020 – 10 Nov 2025 | 58.12% | 57.02% | +1.10 [−0.16, +2.27] |
| Desk, same span, 1,276 dates | 58.54% | 56.90% | +1.65 [+0.31, +2.98] |
| Desk, 11 Nov 2025 – 17 Dec 2026 | 51.76% | 52.94% | −1.18 [−5.88, +3.14] |

**Return magnitude and probabilities.** Chart XGBoost reduced squared error versus a zero forecast by 4.09% on the earlier paper dates and 0.07% on the later dates. The paired interval for the mean squared-error reduction includes zero on the later sample. Mean absolute error there was worse than zero change, 0.00631 versus 0.00605. Logistic regression with chart features also had worse binary Brier loss than the historical fraction of rises in both periods, 0.25414 versus 0.24989 and 0.25590 versus 0.24970. A sign from a return regressor is not a calibrated probability.

#### Design and limits

- The audit uses 6,373 processed rows from the authors. Dropping one row to shift indicators leaves 5,097 initial training rows before the original test dates. Independent calculations from closing prices reproduce the shifted features wherever the file has enough preceding prices. For the later sample I trained from the Desk's own history with 6,478 initial training rows. I did not join incompatible closing levels across feeds. The extension begins after the public prediction file ends, before the preprint was released. All tests are retrospective.
- Features comprise the previous 20 log returns, 5- and 20-session sample standard deviations, a 10-session mean and RSI from 14 simple price changes. I kept the authors' duplicate 20-session volatility column for the matched XGBoost experiment. It adds no new observation. Linear models use one copy. There were no exact zero test returns. For logistic fitting, historical ties count as non-rises.
- Training expands every 20 sessions with updated daily features. This differs from the authors' daily refit. I transferred their [fixed parameters](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/results/nepse_xgboost_final/models/best_params_expanding_lag20.json), including 730 trees and depth 9, with two CPU threads. These settings were selected under the original flawed inputs. I did not retune for the corrected inputs. Ridge uses penalty 100 and logistic regression C = 0.1 with training-only standardization. AR(1) includes an intercept.
- The return sign is scored directly. Balanced accuracy averages the up and down recalls. Return R² relative to zero is one minus the ratio of squared errors to squared actual returns. Brier loss is mean squared probability error for binary predictions. Smaller losses are better.
- Differences use 5,000 paired circular bootstrap draws of contiguous dates, seed 20261223. Index intervals use 20-date blocks with 10 and 40 in the saved results. The conclusions for the primary index comparison persist at all three lengths. Intervals are descriptive percentiles conditional on observed forecasts. They omit training, feed revision and model-selection uncertainty. There is no correction for all exploratory comparisons.

### What the stock chart model gets right and misses

I re-scored the Desk's saved chart probabilities on the matching market snapshot. The 100 target sessions run from 13 July through 18 December 2026. Of 26,502 mature forecasts, 26,448 had a comparable close and 54 did not. The last origin with pending outcomes is excluded. These forecasts were reconstructed historically and the chart features were explored on this period.

**Equal weight per target date.** The model achieved 58.01% three-way accuracy versus 54.26% for always down, 46.47% for repeating the stock's last direction and 46.93% for reversing it. Its difference from always down was +3.75 points with a paired interval of +1.04 to +6.82. The previous blend was a tougher control at 57.51%. That difference includes zero in its interval.

**Pooled counts by class.** A forecast's label is its largest probability. The class counts below pool shares, so their pooled accuracy can differ slightly from the mean across dates.

| Actual outcome | Called down | Called flat | Called up | Share of actual class detected |
|---|---:|---:|---:|---:|
| Down | 12,837 | 0 | 1,519 | 89.42% |
| Flat | 812 | 0 | 141 | 0.00% |
| Up | 8,633 | 0 | 2,506 | 22.50% |

When the model called a rise, **60.15%** of those calls were correct. It missed 8,633 of 11,139 rises. The distinction matters if the intended use is finding opportunities. The model assigned nonzero probability to flat outcomes but never ranked that class first. Its three-class mean recall was 37.31%.

| Highest forecast probability | Scored | Mean probability | Observed accuracy | Down calls | Up calls |
|---|---:|---:|---:|---:|---:|
| Below 50% | 2,002 | 49.13% | 47.25% | 1,153 | 849 |
| 50% to below 60% | 13,377 | 55.03% | 53.67% | 10,682 | 2,695 |
| 60% to below 70% | 9,282 | 64.17% | 63.79% | 8,703 | 579 |
| At least 70% | 1,787 | 72.94% | 72.58% | 1,744 | 43 |

The 72.58% figure describes a small, mostly bearish subset. Only 43 high-confidence forecasts called for a rise. Thresholding alone would obscure coverage and the direction of the calls.

#### How much of the ranking signal remains after the open?

I sorted all eligible shares each session by P(up) − P(down) before checking any future price. Each tenth contains the ceiling of one-tenth of the issued names, with symbol order breaking ties. Comparisons use yesterday's largest percentage declines, the highest trailing 20-session returns and the highest close location within today's high–low range. Zero range gets a neutral location of 0.5. These simple comparisons were exploratory additions.

I split each log price change into the change from the decision close to the next open and the change from that open to the close. Means weight shares equally within a date and then dates equally. One basis point (bp) is 0.01 percentage point. Rounding can make the components differ slightly from their displayed sum.

| Group | Scored / issued | Rose by next close | To open, bp | Open to close, bp | Total, bp |
|---|---:|---:|---:|---:|---:|
| Chart top tenth | 2,685 / 2,689 | 60.00% | −4.7 | +39.1 | +34.4 |
| Chart bottom tenth | 2,685 / 2,689 | 26.50% | −84.5 | +6.2 | −78.3 |
| All eligible | 26,448 / 26,502 | 42.14% | −33.8 | +23.2 | −10.6 |
| Biggest prior-day losers | 2,687 / 2,689 | 48.58% | −39.9 | +34.8 | −5.2 |
| Highest 20-day momentum | 2,678 / 2,689 | 43.15% | −40.3 | +17.5 | −22.8 |
| Highest close location | 2,686 / 2,689 | 31.19% | −79.3 | +25.2 | −54.1 |

Three distinctions matter.

1. The top tenth rose **33.50 points** more often than the bottom tenth, with an interval of 30.46 to 36.41. The top group's mean predicted rise probability was 50.81% versus 60.00% observed. Useful ordering and probability calibration are different properties.
2. The top-minus-bottom log return spread was 112.7 bp. Of that, 79.9 bp, about **71%**, was already present by the next opening price. Both groups had negative average gaps. The advantage came largely from avoiding the worst openings.
3. From open to close, the top tenth beat the full group by 15.8 bp [10.2, 21.6]. It beat prior-day losers by only **4.3 bp [−6.9, +17.4]**. This last comparison is too uncertain to establish a reliable post-open advantage over simple reversal.

Intervals use paired 10-date blocks, with 5 and 20 in the full results. The overnight and session split is a price diagnostic. It assumes no ability to enter at yesterday's close, obtain an opening fill, sell on the same day or short the bottom group. It does not deduct costs. The data rules screen discontinuities but cannot recover historical membership, every corporate action, contemporaneous availability or the order book. Surviving issuers and shared market moves limit inference. The 26,448 observations share just 100 target dates.

### Longer history for the chart model

The last 100 target sessions in each year from 2019 through 2025 gave 700 dates and 114,706 comparable outcomes. The chart model scored 53.75% three-way accuracy, versus 53.20% for the preceding blend and 51.06% for historical frequencies. The chart model's Brier loss was 0.53739 versus 0.53895 for the preceding blend. These were selected year-end windows with overlapping training histories and a later company directory.

## 3. Sector, volatility and cost experiments

### How the test works

The verified Baral vintage supplies a 2017–26 panel. Training expands each January from 2023. Each model can see only outcomes ending **before** its first decision date, including the extra day needed to enter at the next open. The 2026 model trained through 31 December 2025. The earlier studies already examined this history. The displayed forecast uses a separate final fit on resolved observations through 17 December 2026. The app recomputes current features on later snapshots without refitting the archived research weights.

I used the existing V6 data and transaction conventions, including 21 comparable bars, a 0.02 percentage point continuity tolerance and the snapshot company directory. Rankings precede future eligibility checks. Ties use symbol order. Each date has equal total weight. The 95% intervals use 2,000 circular resamples with blocks of 40 observations in date order. Within regime summaries these are successive dates in that group. Intervals omit parameter search and revision uncertainty. The folds follow [rolling forecast origin evaluation](https://otexts.com/fpptr/tscv.html).

### Sector ranking and costs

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

### Market regime and volatility

Trend is rising when the index exceeds its level 20 sessions ago. Elevated volatility means the trailing 20-session root mean square (RMS) log return exceeds its 60-session counterpart. These states use prices through the decision close. The numerical forecast uses standardized trailing 5-, 20- and 60-session RMS inputs and a ridge regression with penalty 20, floored at zero. The target is RMS daily index movement across the next 20 sessions. This adapts the multi-horizon idea in [Corsi's volatility research](https://statmath.wu.ac.at/~hauser/LVs/FinEtricsQF/References/Corsi2009JFinEtrics_LMmodelRealizedVola.pdf) to available daily closes.

Across 885 origins, mean absolute error fell from 0.407% to 0.356% in daily volatility units, a relative reduction of **12.6%**. The paired improvement interval was 0.006 to 0.094 percentage points. RMSE fell from 0.532% to 0.444%. Mean predicted volatility was 1.188% versus 1.111% observed. Improvement was smallest in 2026.

| Decision state | Net origins | Sector top tenth | V6 top tenth | Volatility MAE, model / trailing |
|---|---:|---:|---:|---:|
| Non-rising, elevated | 135 | −2.62% | −3.18% | 0.421% / 0.538% |
| Non-rising, normal | 292 | +1.59% | +1.82% | 0.332% / 0.410% |
| Rising, elevated | 250 | −0.02% | −1.62% | 0.380% / 0.437% |
| Rising, normal | 207 | +0.10% | +0.15% | 0.317% / 0.281% |

Treat those differences as descriptive. The regime split was not a tested rule for entering or avoiding trades.

### Finding rising stocks

The dedicated model uses binary logistic regression with C = 0.15. Inputs include 56 price, pressure, sector and market features, standardized using training data only. A rise means a higher close on the very next index date. Unchanged prices count as non-rises. Across 904 dates and 200,923 comparable outcomes, the top fifth rose 51.89% of the time, versus 47.41% for prior-day losers. The paired advantage was 4.48 points [3.89, 5.09]. Binary Brier loss was 0.2433 versus 0.2467 for historical frequency. Historical frequency supplies a probability benchmark but cannot order stocks on a date.

From 13 July through 18 December 2026 the original chart model led the dedicated model at equal selection size. The chart top fifth averaged 56.54% precision, versus 52.56% for the dedicated model. The latter's daily precision difference was −3.97 points [−5.10, −2.87]. The original chart probabilities remain the sorting key for **Rise chance**.

#### Recalibration and selection size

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

### Why a seemingly accurate profit classifier can fail

The average size of the return error fell by 0.27 percentage points relative to the first V6 model. The 95% date-block interval for this improvement was 0.05 to 0.49 points. The historical profit classification still trailed the simple baseline. The model assigned at least 50% probability to just 37 of 166,800 scored trades. Six of those trades were profitable. This threshold missed 66,438 of 66,444 profitable cases. The model has little value as a binary profit signal in this test.

| Forecast | Accuracy at 50% | Brier loss | Mean absolute net error |
|---|---:|---:|---:|
| Chart model | 60.88% | 0.24023 | 7.36 pp |
| Original V6 | 60.45% | 0.24643 | 7.62 pp |
| Expanding historical averages | 60.90% | 0.24002 | 7.59 pp |

The mean predicted chance of profit was 43.23% and the observed rate was 39.10%. The accuracy difference versus original V6 had a 95% interval of −2.39 to +2.91 points. The Brier loss reduction had an interval of −0.00419 to +0.01841. Counts pool companies. Accuracy, probability scores and return averages weight each date equally. The code uses the same 884 origin dates, 196,242 mature forecasts, fees and screening rules for both versions. Forecasts for 29,442 mature cases were unscorable.

The revised top tenth returned −0.30% after costs and −0.87% under stress. Its fitted return averaged +0.44%. Of 19,990 selected trades, only 13,169 were scored. The average excess return on 883 paired dates was +0.48 points with a 95% interval from −0.66 to +1.70. Missing exits and thin trading were unusually common in that group. These are hypothetical individual trades. The comparison has yet to establish a profitable strategy.

## 4. How long to hold

This earlier comparison used market trend, stock performance relative to the index and same-date volatility groups. It used ten-share positions. Compare these results separately from the 100-share sector model. Brier loss measures probability error, with lower values preferred.

### What the comparison found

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

### Proposed duration experiment

Select among cash and a small set of realistic holding periods using only information available at entry. Compare the full selection rule with a fixed holding period, a suitable low-turnover portfolio and doing nothing. Use identical capital, calendars and withdrawal constraints. Include reinvestment frequency, cash returns, tax, dividends, corporate actions, missing fills and the first date the money is needed. Use non-overlapping cohorts and sensitivity tests for unavailable exits. Report how much of any apparent advantage comes from time invested, market exposure and selective scoring.

Distinguish the holding period from a deadline for accepting the entry price, a scheduled review and a condition that would invalidate the investment. A historical 240-session group average cannot by itself justify telling someone to hold a particular share for one year.

## 5. Household advice and stock decisions

No personal holdings, income, balances, risk limits or goals have been supplied. Use the following as a design specification and fictional test. Never infer the user's finances from the app's defaults.

### What professional advice covers

The [Financial Planning Standards Board](https://fpsb.org/about-financial-planning/financial-planning-process/) describes six elements, from agreeing on the relationship through review. The [CFP Board standards](https://www.cfp.net/ethics/code-of-ethics-and-standards-of-conduct) distinguish seven steps, including identifying goals, comparing alternatives, presenting recommendations, implementation and monitoring. Different professionals have different scopes. These international standards inform the design. Nepal's legal framework is discussed separately below.

| Responsibility | What the adviser should find out | The decision the user should receive |
|---|---|---|
| Scope and conflicts | Who is served, who is paid, incentives, data limits, who can act | What is covered, what requires a specialist, when the analysis expires and who decides |
| Cash flow and net worth | Reliable take-home pay, remittances, seasonal income, essential and discretionary costs, dependants, assets and debts | Monthly surplus, upcoming shortfalls, emergency reserve gap and affordable recurring savings |
| Debt | Effective rates, floating-rate resets, prepayment charges, collateral, minimums and due dates | What to pay first, what refinancing would save, what cash must stay accessible |
| Family protection | Dependants, essential income, medical risk, insurance terms, employer benefits and exclusions | Coverage gaps and questions for a licensed insurance professional |
| Goals | Education, housing, retirement, family obligations, target amount, currency, date and flexibility | Amount to save monthly, feasible dates, and what must change if a goal is behind |
| Retirement | Expected expenses in today's rupees, pension rights, Social Security Fund, provident fund or other benefits, eligibility, illiquid assets | Projected spending gap, inflation and longevity stress, and a plan for withdrawals through a market decline |
| Investing | Current holdings, cost records, sector exposure, funds, deposits, maturity dates, liquidity and restrictions | Target allocation ranges, a plan for new cash, an explicit decision for every holding and a short list of potential purchases |
| Tax and records | Tax status, acquisition lots, corporate actions, realized gains, distributions and broker notes | Estimated after-tax proceeds, missing evidence and questions to take to a tax practitioner |
| Succession and incapacity | Nominees, trusted contacts, dependants, ownership, documents and access arrangements | Checklist to review nominations, wills and authority with appropriate local professionals |
| Behavior and review | Previous losses, panic sales, concentration, borrowed funds and pressure from tips | A written decision policy, reminders before emotional trades and a review after major changes |

**First meeting.** Ask for ranges where possible. Start with six questions. Collect more detail only when a particular decision needs it.

1. What amounts must be available, on what dates, and which goals could move?
2. How much comes in during a normal month and a bad month? What must go out, including household support?
3. How much cash is accessible today? Which deposits, payments and loan balances are committed, and at what rates?
4. What is already owned, including shares, funds, employer-linked assets, retirement balances and property? What is pledged or pending settlement?
5. How much loss in rupees would force a change in household plans? How much could you tolerate emotionally?
6. Are you investing for income, long-term growth or a separate trading budget? What may the adviser do or never do?

If only a symbol and a budget are known, provide company research and a list of missing inputs. Do not assume the entire budget is risk capital. A user's wish to earn a large return does not increase their capacity to bear loss.

### Why advice should be judged differently from a stock predictor

| Evidence | Finding relevant to this project | Decision implication |
|---|---|---|
| [D’Acunto, Prabhala and Rossi, 2019](https://academic.oup.com/rfs/article-abstract/32/5/1983/5427774) | The effects of automated advice differed with initial diversification. Some already diversified users traded more. | Measure improvement over each person's starting portfolio. More activity is a poor success measure. |
| [Mullainathan, Noeth and Schoar, 2012](https://www.nber.org/papers/w17929) | In an audit study, advisers sometimes reinforced performance chasing and higher-fee choices consistent with their own incentives. | Show a cheaper alternative, the no-trade option and all compensation or sponsorship. Keep a record of rejected ideas. |
| [Barber and Odean, 2000](https://faculty.haas.berkeley.edu/odean/papers%20current%20versions/individual_investor_performance_final.pdf) | In a US brokerage sample the most active investors performed poorly after trading costs. | Every replacement must earn back exit, entry, tax and execution costs. |
| [SEC and FINRA investor alert](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-alerts/investor-56) | Automated tools may omit outside holdings, taxes, family circumstances and relevant alternatives. | Display what the assessment covers and what remains unknown. Ask again when a material input changes. |
| NEPSE Desk sector study | On 884 decision dates the top tenth averaged +0.15% net, −0.43% under stress and −2.77% in the 2026 segment. The interval for mean net return included zero. 4,291 of 19,990 selections were unscored. | Do not promise that the highest-ranked company will make money. Require a separate, credible valuation and a feasible exit. |
| Desk stock audit | Roughly 71% of the difference between high- and low-ranked stocks had already appeared by the next open. | Reassess at an executable price. A predicted close-to-close gain may be unavailable to a new buyer. |

The international studies inform the design. Their effect sizes cannot be transplanted to Nepal. The local review of 13 Nepal studies also separates next-day forecasts, valuation, market behavior and portfolio returns. None supplies the missing household information.

### Agree on the household rules before choosing shares

Write a one-page investment policy that the person can read, amend and approve. Include the goals in order of importance, protected cash, investable accounts, time horizons, restrictions, target ranges, position and sector limits, acceptable loss in NPR, benchmark, review dates and reasons to pause. Keep a separate allocation for speculative trading if the user wants it. Never replenish that allocation automatically from emergency or education money. See the [CFA Institute individual investment policy guide](https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf).

**Calculate available money twice.** For a one-time purchase, subtract protected reserves, known near-term commitments and unsettled obligations from accessible cash. Avoid deducting a goal twice if it already has its own account. For recurring contributions, start with dependable income less ordinary costs, required payments, annual bills spread across months and agreed goal contributions. A bonus received once can fund a one-time investment without supporting a recurring commitment.

**Separate three types of risk.** Capacity is the loss the household can absorb without missing an essential goal. Tolerance is the loss the user can live with without abandoning the plan. Required return is what the goals mathematically demand. When the first two are too low to support the third, show alternative savings amounts, dates or goal sizes. A higher-risk portfolio cannot guarantee that the shortfall disappears. See [CFA Institute on risk profiling](https://rpc.cfainstitute.org/research/foundation/2017/new-vistas-in-risk-profiling).

**Stress the household together.** Model an income interruption, a large medical expense and a market drop at the same time. An employee of a bank who also owns bank shares and a bank-heavy fund has linked risks. A household relying on construction income and holding several leveraged infrastructure firms can face similar exposure. Count underlying fund holdings when available. State the uncertainty when they are unavailable.

**Test the alternatives available in Nepal.**

| Alternative | What to compare before committing |
|---|---|
| Accessible savings or a deposit ladder | Withdrawal rules, break penalties, maturity and net interest. [DCGF](https://www.dcgf.gov.np/post/welcome) describes a combined NPR 500,000 limit for savings and fixed deposits per natural depositor per member institution. Verify membership and product eligibility. Do not count separate accounts at the same institution as separate limits. |
| Additional loan repayment | Interest saved less penalties and loss of liquidity. Check whether the rate can reset. Compare against a risky investment on an after-cost basis. [Investor.gov guidance on expensive debt](https://www.investor.gov/introduction-investing/investing-basics/save-and-invest/pay-credit-cards-or-other-high-interest) |
| Government savings securities | Check the current issue, eligibility, rate, maturity and early-sale terms with the [Public Debt Management Office](https://pdmo.gov.np/content/78/civil-savings-settlement---foreign-jobs-in/). A historical issue is no evidence that subscriptions are open today. |
| A regulated pooled fund | Verify scheme status, portfolio concentration, fees, valuation date, liquidity, redemption rules and overlap with direct shares. [SEBON scheme records](https://www.sebon.gov.np/uploads/2025/11/17/fvOklmnyd8vBqEhMn4PylKD0qvLS8BYrxwMVY4Rr.pdf) supply examples. Verify current terms with the manager. |
| Benefits and retirement accounts | Use the person's actual benefit statement, vesting, access rules and survivor protection. Distinguish near-term cash from deferred benefits. The [Social Security Fund's scheme materials](https://www.ssf.gov.np/images/page_content/16505275768199_SSF_Schemes_np.pdf) give background. |
| Direct NEPSE shares | Require a price-sensitive case, ability to hold through declines, an exposure limit and a credible way to sell. Compare with leaving existing assets alone. |

Emergency savings depend on actual needs and uncertainty. There is no universal number of months for every household. The [CFPB reserve guide](https://www.consumerfinance.gov/an-essential-guide-to-building-an-emergency-fund/) and [Investor.gov allocation guide](https://www.investor.gov/introduction-investing/getting-started/asset-allocation) are useful general references.

### From a company to a recommendation

Use an ordered decision process. A single weighted score can let a strong price chart hide an unaffordable purchase, an accounting problem or a missing disclosure.

1. **Can this household invest now?** Protect reserves and obligations. Establish the horizon and the maximum amount exposed to loss. If no capacity remains, recommend zero new shares.
2. **Can we trust the evidence?** Verify the issuer, share class, price timestamp, latest published filings, auditor opinion, corporate actions, trading status and unexplained price changes. Check source publication and effective dates separately. A missing notice feed is an unknown. A stale quote cannot support an actionable entry.
3. **What does the business earn in a normal year?** Separate recurring profit from revaluations, loan recoveries, asset disposals, one-time tax effects and temporary commodity or water conditions. Reconcile the share count after bonuses, mergers and rights.
4. **What is already priced in?** Value the business under downside, base and upside assumptions. Show the earnings, growth, return on equity or cash generation implied by today's price. Compare with peers and the company's own cycle. A price decline alone does not create value.
5. **Does ownership improve this portfolio?** Recalculate cash, issuer weight, industry weight, liquidity and loss under a common market shock. Evaluate all proposed purchases together. Two individually affordable ideas can spend the same money.
6. **Is this the right entry?** Use price trend, volatility, volume, market breadth and closing pressure to assess timing and likely execution. Recheck the actual entry against a maximum acceptable price. A short-term chart signal should neither repair a broken business case nor trigger a long-horizon exit by itself.
7. **Compare with doing nothing.** Estimate proceeds after charges and tax across plausible scenarios and compare with the actual alternative over the same horizon. Require an advantage large enough to survive reasonable errors in valuation or execution. State what fact would reverse the conclusion.

The adviser should give separate answers for **someone who owns the stock** and **someone considering a purchase**. A reasonably valued holding may be worth keeping while new money goes elsewhere.

| Decision | When it applies | What the adviser must state |
|---|---|---|
| Buy or add | Suitable, sufficiently attractive price, evidence current, risk and liquidity limits pass | Maximum entry, maximum quantity, cash left, adverse loss, intended horizon, comparison and expiry |
| Watch or wait | Business looks acceptable but price, timing or an event is unfavorable | The price or evidence that would justify another review |
| Avoid for this person | Conflicts with the goal, duplicates a risk or has a poor downside relative to alternatives | Specific reason, how long it applies and the preferred use of cash |
| Insufficient evidence | A material filing, adjustment, quote or account detail is unresolved | Exactly what is missing, what it could change and how to verify it |
| Hold without adding | Current exposure fits the plan but incremental return is too small | Remaining rationale, risk budget consumed, next review and what would justify adding |
| Trim | A good holding is too concentrated, needed for a goal or dominated by a replacement after costs | Quantity to reduce, new weight, net proceeds and tax implications |
| Exit or seek urgent review | The investment case has failed, a serious governance event arose or the money is needed | Evidence, urgency, feasible execution schedule and an alternative if trading is interrupted |

**Use separate evidence labels.** Report source quality, valuation sensitivity, forecast calibration and execution uncertainty separately. If the model estimates a 60% chance of a rise, the remaining questions are how large the gain or loss could be and when the investor could enter. For example, 60% at +2% and 40% at −5% gives an expected −0.8% before costs. The hit rate alone cannot justify a purchase.

### How to research NEPSE companies

Use issuer filings and official notices for material facts. Cross-check discrepancies against the exchange and relevant regulator. Record the original document, its publication time, corrections, fiscal period, units and whether figures are audited, company-only or consolidated. Treat data mirrors and news as discovery sources. A rating rationale can inform the credit-risk analysis. It cannot establish an attractive equity price.

| Company type | Evidence that matters | Warning signs and valuation checks |
|---|---|---|
| Banks and finance companies | Loan growth, nonperforming loans, provisions, capital buffer, funding costs, recurring return on equity, distributable profit | Low price to book can reflect weak assets. Stress higher credit losses and lower margins. Cross-check book value against sustainable returns and cost of equity. [NRB bank supervision report](https://www.nrb.org.np/contents/uploads/2026/06/BANK-SUPERVISION-REPORT-2025.pdf) |
| Microfinance | Borrower repayment, portfolio at risk, restructuring, credit costs, funding access and applicable limits | Require evidence that collections and borrower economics support profit. Reconcile loan growth with delinquency and provisions. Check current NRB directives before assuming distributions. |
| Operating hydropower | Actual versus contracted wet- and dry-season generation, outage history, tariff schedule, project life, debt service, receivables and plant maintenance | Stress low water, payment delays, line outages and financing costs. Value contracted cash flows over the remaining project life. [Example Nepal credit review](https://www.careratingsnepal.com/upload/CompanyFiles/PR/202602070206_Yambaling_Hydropower_Limited_-_Issuer_Rating_Reaffirmed.pdf) |
| Hydropower under construction | Physical and financial progress, remaining capital, cost overrun, approvals, connection readiness and commercial operation date | Model delays and possible equity calls. Recalculate value per share after plausible rights issuance. Avoid treating installed capacity as cash flow. |
| Life and non-life insurers | Solvency, actuarial reserves, investment exposure, claims trends, reinsurance and underwriting performance | Separate life from non-life comparisons. Test whether profit depends on investments or reserve changes. [Nepal Insurance Authority solvency directive](https://www.nia.gov.np/Admin/images/Law/Directive/674812c863d86_1732776648.pdf) |
| Manufacturing, hotels and trading | Normalized margins, occupancy or capacity use, currency exposure, debt, cash conversion and capital expenditure | Test demand shocks and financing needs. Separate gains on asset sales from operating earnings. |
| Holding and investment companies | Current asset values, group debt, cross-holdings, related parties and liquidity | Calculate assets less liabilities without counting the same underlying business twice. Adjust for taxes, restrictions and holding costs. |

For lenders, [residual income valuation](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/residual-income-valuation) helps connect book value and expected profitability. For operating companies, [free cash flow valuation](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/free-cash-flow-valuation) explicitly accounts for investment needs. Reject a precise target price when the range of reasonable assumptions is too wide. The existing Desk fundamentals study uses two sector-relative ratios. It cannot answer all these questions.

#### Three examples of reading real disclosures

**Nabil Bank · Is the dividend really 15.8% cash?** The [8 October 2026 AGM announcement](https://www.nabilbank.com/news/nabil-bank-concludes-42-agm) describes 5% bonus shares and 10.8% cash. The quoted total cannot be used as the cash yield on the investor's purchase price. For illustration, if the applicable base were NPR 100 and someone paid NPR 500, gross cash of NPR 10.80 would be a **2.16% cash yield** before tax. Check entitlement, payment and the current share count. Bonus shares increase units and require an adjusted price comparison. They do not create an extra 5% of spendable income.

**Standard Chartered Bank Nepal · Does a high capital ratio make it cheap?** The [17 October 2026 Basel III disclosure, page 3](https://av.sc.com/np/content/docs/np-basel-iii-quarterly-oct-two-six.pdf#page=3) reports common equity Tier 1 of 17.61% and total capital of 19.01% relative to risk-weighted exposures. Those numbers answer a capital question. Before a buy decision, check asset quality, profit available to ordinary shareholders, sustainable return on equity and the market premium to book. A financially strong bank can still be expensive.

**Butwal Power Company · Does growing generation guarantee a better investment?** Its [2024–25 annual report](https://www.bpc.com.np/images/annualreport/Annual_Report_2024-2025.pdf#page=18) reports generation of 140.063 GWh, up 4.71%. The same report describes buying electricity at higher rates during certain peaks or shutdowns and a decline in finance income as funds went toward projects. Ask how much operating cash remains after capital spending and debt service. Obtain later disclosures before any present-day conclusion.

These are dated examples, not assessments of the companies' current value. None has been screened against the user's circumstances.

### A complete decision for a fictional household

**Goal.** This household has a long-horizon growth account and a tuition payment due next year. It chose an emergency reserve of six months at NPR 30,000 per month. Its own policy allows up to 5% in a single company and 20% in one sector. The household has no existing holding in the fictional bank below. Assume the earnings evidence, quote, liquidity, trading permissions and alternative-investment review have passed unless a scenario states otherwise.

| Cash and portfolio check | NPR |
|---|---:|
| Accessible cash | 360,000 |
| Less emergency reserve | −180,000 |
| Less tuition set aside separately | −100,000 |
| Less planned expensive debt repayment | −40,000 |
| Less other pending payment | −10,000 |
| Free cash for consideration | **30,000** |
| Existing investments after accounting for pending obligations | 370,000 |
| Investment portfolio including free cash | **400,000** |
| Single-company allowance | 20,000 |
| Remaining bank-sector room after NPR 65,000 already invested | 15,000 |
| Maximum loss allowed in the specified adverse scenario | 3,000 |

#### Price and business assumptions

Assume a fictional mature bank with credible adjusted book value of NPR 250 per share. For a stable-growth illustration, justified price to book equals **(sustainable return on equity − growth) ÷ (required equity return − growth)**. This assumes stable profitability, internally consistent retention and growth, clean-surplus accounting and a required return above long-run growth. It is highly sensitive to inputs. A rapidly changing or distressed lender needs a more detailed analysis.

| Scenario | Return on equity | Required return | Growth | Implied value today |
|---|---:|---:|---:|---:|
| Adverse | 11% | 15% | 3% | NPR 166.67 |
| Base | 17% | 13% | 5% | NPR 375.00 |
| Favorable | 19% | 12% | 5% | NPR 500.00 |

At NPR 300 the market pays 1.2 times book. With the base growth and required return, that price implies sustained return on equity of 14.6%. The research question is whether 17% can hold up after realistic credit losses. If the analyst can justify only 14%, the base value falls to NPR 281.25. That alone reverses the case for buying at 300.

#### Supporting analysis available on request

> **Conditional buy for the long-term account.** At NPR 300, consider up to 20 shares of this fictional bank. Budget NPR 6,000 for the shares and keep NPR 120 aside for the illustrative round-trip cost allowance. Do not use the tuition or emergency money. You would have NPR 23,880 of the free cash left after setting aside that allowance. A decline to the adverse value would cost about NPR 2,787 including the assumed friction. A failure could lose the entire purchase plus costs. If that would jeopardize your goal, pass.
>
> The idea depends on sustainable earnings, adequate provisions and no unexpected dilution. Review it when the next financial results arrive, immediately after a material regulatory or credit event, or before placing an order if the price changes. This entry decision expires after the next trading session. Do not chase a gap above the limit.

**How the quantity was reached.** The household also chose a 15% discount to base value, a 2% round-trip friction allowance on the purchase value and hypothetical increments of 10 shares. These are deliberately simple example inputs. In practice use the current instrument rules, price, actual fee brackets and the investor's tax treatment.

- The valuation ceiling is 85% of NPR 375, or **NPR 318.75**. The price alone does not determine order size.
- At NPR 300 the adverse loss per share would be 300 − 166.67 + 6 = **NPR 139.33**. The loss budget permits about 21.5 shares. Rounding down allows 20. Free cash, issuer and sector limits permit that size.
- The price ceiling for **20 shares** under the loss budget is about **NPR 310.46**. At NPR 315, the stress loss on 20 shares would be about NPR 3,093, so at most 10 fit. At NPR 319 the valuation rule rejects the purchase at any size.
- The adverse value is a modeled scenario, not a floor. If the household's NPR 3,000 limit is instead a hard maximum under complete failure, even 10 shares at 300 plus costs exceed it. The answer is **zero shares** at that price.

| Changed fact, same company | Revised recommendation |
|---|---|
| Tuition rises by NPR 35,000 | No purchase. The household has a NPR 5,000 funding gap. |
| Bank exposure already equals NPR 80,000 | Avoid adding. Consider using fresh savings to diversify. |
| Existing holding fits its allocation, quoted price NPR 340, base case intact | Hold without adding, subject to an after-tax comparison with selling. |
| A filing materially weakens the earnings case | Withdraw the buy case. Revalue existing shares and examine whether an orderly reduction or exit is warranted. |
| Unverified rights issue or a stale quote | Pause the recommendation and identify the official document or current price needed. |

**A review should also tackle the budget.** Suppose a separate NPR 240,000 goal is due in 24 months and already has NPR 48,000 set aside. Ignoring interest and any change in the goal price requires NPR 8,000 monthly. If sustainable surplus is NPR 6,000, the gap is NPR 48,000 over the period. Extending the remaining saving period to 32 months, adding NPR 2,000 monthly or reducing the goal are explicit alternatives. A speculative stock forecast should never silently fill the gap.

### Nepal-specific execution, privacy and legal questions

**Settlement.** [CDS and Clearing](https://cdsc.com.np/cmsettlementprocedure) describes a T+2 settlement cycle. Show cash on hand, amounts due and proceeds pending separately. Reconcile applicable broker payment and securities-transfer instructions. Confirm bank credit before promising money for a household payment. Model partial fills, halts and inability to exit. A stop price is a review instruction, with no guarantee of a fill.

**Costs.** [SEBON's commission schedule amendment](https://sebon.gov.np/uploads/2024/05/17/DkuBfohqAhpu8im8aKSMajgCyi9JGLusaXJCCNtV.pdf) and [Nabil Stock Dealer's published tariff](https://www.nabilstockdealer.com.np/commission-rate/) provide checks on brokerage, transaction fees and depository charges. Apply each component once and reconcile with contract notes. Fixed charges matter for small orders. Check the [Inland Revenue Department's Finance Act 2083](https://ird.gov.np/content/13566/economic-act--2083--date-of-publication-in/) and applicable current rules against residency, investor status, holding period, adjusted cost basis and withholding. The research model's simplified tax assumption is unsuitable for preparing a personal tax return.

**Confidentiality.** Nepal's [Privacy Act, 2075](https://lawcommission.gov.np/content/12261/the-privacy-act-2075/) addresses private information including property details. Collect the minimum needed with consent, allow correction and deletion, and keep personal records separate from any public Desk bundle, report or download. Start with approximate amounts and anonymized holdings. Never ask for MeroShare or TMS passwords, transaction PINs, one-time codes or a broker's trading credentials. Keep signing and order approval with the user.

**Private tool versus service to others.** The [Securities Act, sections 56 and 63](https://sebon.gov.np/uploads/uploads/s8Q7PjHZJ0VcwO2xUXdJQRwzQorL3cSz7YJDwoYR.pdf#page=36) requires licensing for securities business and lists investment management and investment consultancy as categories. [Section 76](https://sebon.gov.np/uploads/uploads/s8Q7PjHZJ0VcwO2xUXdJQRwzQorL3cSz7YJDwoYR.pdf#page=49) addresses client objectives, advice, conflicts and records for securities businesses. [Section 71](https://sebon.gov.np/uploads/uploads/s8Q7PjHZJ0VcwO2xUXdJQRwzQorL3cSz7YJDwoYR.pdf#page=45) separately addresses collective investment schemes, including advice on participation. [Sections 96–99](https://sebon.gov.np/uploads/uploads/s8Q7PjHZJ0VcwO2xUXdJQRwzQorL3cSz7YJDwoYR.pdf#page=65) address market influence, deception and misrepresentation. [SEBON has warned about unauthorized promotion of specific shares](https://www.sebon.gov.np/uploads/2023/12/08/JgZwxk32nf70SmIIekxnnujJZL9tVNTHpU4h0rIO.pdf).

This review did not establish a specific exemption or licensing determination for a private, single-user automated tool. Do not infer an entitlement to distribute tips or manage other people's accounts. Before offering individualized calls to others, charging fees, publishing alerts, arranging fund participation or exercising discretion, check the controlling Nepali text, amendments and [current SEBON regulations](https://sebon.gov.np/regulations) with Nepal-qualified counsel or SEBON. Confirm the exact permitted activity of any [intermediary](https://sebon.gov.np/index.php/intermediaries/merchnat-bankers). Calling a recommendation educational does not by itself resolve that question.

### What a useful ongoing service would deliver

| Timing | Deliverable |
|---|---|
| First review | Household balance sheet, cash-flow calendar, goals in priority order, protection gaps and written investment policy |
| Each available market update | Changes since the prior review, action or no action for holdings, any new candidate with a price ceiling, adverse loss and expiry, plus data gaps |
| Before a proposed trade | Reprice the whole order, show the effect on cash and existing holdings, verify current notices, list fees and record user approval |
| After a trade | Confirm actual price, fees, settled quantity, acquisition cost, resulting exposure and the next review trigger |
| Monthly | Savings against plan, upcoming bills, reserve coverage, debt progress, fund overlap, returns after costs and avoidable turnover |
| Quarterly or on a material event | Revisit valuations, portfolio weights, recommendation errors, income security and goal feasibility. Use new contributions before incurring avoidable sale costs. |
| Annually or on family change | Recheck tax records, retirement projections, insurance gaps, dependants, nominees and the entire policy |

**Daily answer.** Use the two lines at the beginning of this brief. Keep pending obligations, the strongest argument against the idea and the next review date in the supporting analysis. Distinguish the holding period from the entry deadline. Do not imply continuous monitoring when a data feed or the service is offline.

**Measure whether the adviser helps.** Track goal funding, months of accessible reserves, high-cost debt, shortfalls, concentration and drawdown. For investment outcomes, show the user's money-weighted return alongside a time-weighted strategy comparison. Reconcile deposits and withdrawals. Evaluate dividends, rights, taxes, transaction costs and cash drag. Compare each decision with holding the original portfolio, a suitable low-turnover alternative and the relevant deposit or debt alternative over matching dates. Record avoided purchases that later rose as well as losses avoided.

**Evidence before trust.** Freeze recommendations with decision time, original inputs, target horizon, executable price assumptions, rationale and invalidation conditions. Preserve revisions separately. Score all opportunities, including no-action days and unavailable exits. Compare rise detection at equal coverage and returns at equal risk. Test income loss, jointly falling sectors, dividend cuts and delayed exits. Reject any approach that repeatedly breaches protected cash or relies on favorable fills. An independently reviewed financial plan and a prospective record across different markets would provide stronger evidence than another optimization of this archive.

## 6. Prior literature review

### Scope and method

I searched for empirical work on Nepalese equities and the NEPSE index, then selected international studies that explain how to test technical patterns, rank stocks, control repeated searches or measure economic value. The question was whether information available at one close improves a defined forecast beyond a feasible baseline. A separate question was whether any improvement survives the delay to a possible entry and subsequent costs.

The search covered Nepal Rastra Bank (NRB), Nepal Journals Online, journal publishers, university and working-paper repositories, SSRN, arXiv and the public software repository linked by Malla et al. Queries combined NEPSE or Nepal Stock Exchange with terms including walk-forward, log returns, forecast, random walk, volatility regime, LSTM, sentiment, technical trading, return prediction, transaction costs and momentum. International queries covered technical analysis, data snooping, stock-level out-of-sample prediction and learning to rank. OpenAlex was unavailable because its local credentials helper was missing.

The 13 Nepal studies below cover econometrics, price forecasts, directional forecasts, foreign information and portfolio tests. Six international studies inform the design. I retained named works with an identifiable market, target and result. I excluded product claims, untraceable scores, duplicates and examples without an interpretable target. This is a targeted review with one code and data audit. It has no exhaustive screening count, formal registration or pooled effect size. Studies share time periods, forecast different quantities and use different standards of validation.

**Evidence labels** indicate what I checked. *Audit* includes saved numeric outputs and code. *Text* includes relevant paper sections or tables, sometimes through indexed publisher excerpts. *Abstract* means the conclusion is limited to the accessible summary. Only the Malla study received a computational audit. A result described as reported below is the authors' finding.

### Thirteen studies of Nepal

#### Market behavior and simple models

1. **[Dangol, 2016, NRB Economic Review](https://www.nrb.org.np/contents/uploads/2019/12/5-1.pdf)** · Text. Variance-ratio tests cover the broad market and nine sector indices from mid-July 2000 to mid-July 2010, with a correction for trading effects. The broad index and development banks were consistent with a daily random walk. Weekly tests rejected it. Evidence depends on the sampling interval. A rejection supplies neither an operational signal nor an after-cost return.

2. **[Gaire, 2017, NRB Economic Review](https://www.nrb.org.np/contents/uploads/2019/12/vol29_4-1.pdf)** · Text. Daily index observations from the 2012–15 period support the author's ARIMA and EGARCH specifications using serial dependence and conditional variance diagnostics. The relevant lesson is to separate the forecast of the mean from the forecast of volatility. The fit statistics give no comparable percentage of correct next-day directions.

3. **[Saurav Karki, 2026, NRB Economic Review](https://www.nrb.org.np/contents/uploads/2026/04/vol-37_art2.pdf)** · Text. Daily index data from July 1995 to February 2025 suggest changing predictability and two volatility states, with stronger indications of efficiency in 2021–25. The author estimates average durations near 15 trading days in the calmer state and nine in the higher-volatility state. A regime model for live use must infer today's state from past data alone. Retrospectively smoothed regimes can include future shocks.

#### Neural networks and the price-level problem

4. **[Saud and Shakya, 2020, Procedia Computer Science](https://doi.org/10.1016/j.procs.2020.03.419)** · Abstract. Vanilla recurrent networks, LSTM and GRU were compared across lookback periods for two commercial banks. This motivates testing window length inside the training period. Two selected banks provide limited evidence for banks as a group or for other sectors.

5. **[Shahi et al., 2020, Mathematics](https://www.mdpi.com/2227-7390/8/9/1441)** · Text. The authors combine market features with news for Agricultural Development Bank, with prices from March 2011 to November 2019. The study reports better price forecasts from adding sentiment, including gains for GRU. The target, the single issuer and the news source limit extrapolation. A useful replication would compare a last-close forecast and a price-only network against the same network with timestamped news.

6. **[Pokhrel et al., 2022, Machine Learning with Applications](https://doi.org/10.1016/j.mlwa.2022.100385)** · Abstract. The authors compare LSTM, GRU and CNN on the next index closing level, with 16 predictors spanning market, technical, macroeconomic and text information. LSTM leads their comparison of RMSE, percentage error and correlation. A small percentage error in the index level can coexist with a wrong direction. In the independent audit, simply copying yesterday's close already yields a price R² of 0.9938 on the later study's dates.

#### News and next-day direction

7. **[Dahal, Gupta and Pokhrel, 2024, Econometrics](https://www.mdpi.com/2225-1146/12/2/16)** · Text, especially Tables 8 and 9. The sample covers 2019–23. Of 1,135 observations, 227 were used for testing. On TextBlob features, random forest reports 66.96% accuracy, sensitivity 34.69%, specificity 91.47% and AUC 0.6772. Averaging the two recalls gives **63.08% balanced accuracy**. Almost two-thirds of actual rises were missed. Logistic regression and XGBoost each report 66.52%, about one fewer correct test date. With VADER the best reported accuracy is 55.72% for the neural network. The text representation deserves at least as much scrutiny as the classifier. I could not verify historical first-publication times or an untouched second test window.

8. **[Dahal, 2026, IgMin Research](https://www.igminresearch.com/articles/html/igmin344)** · Text, Tables 3 and 6 and the discussion. For 1,837 observations in 2017–24, the sequential test set contains 368 observations from May 2023 through December 2024. The author reports 54.07% average accuracy for the best VADER LSTM configuration, using ten time steps. Several recurrent architectures gave similar results. The paper discusses turning-point language and numerical news that generic sentiment tools misread. A selected sequence length and repeated neural-network seeds still use one test history. The 2024 and 2026 studies differ in sample, models and preparation, so their gap cannot isolate the effect of time or architecture.

#### Tree models and additional data

9. **[Malla et al., 2026, arXiv preprint](https://arxiv.org/abs/2601.08896)** · Audit. The paper compares expanding and rolling XGBoost with linear, time-series and neural alternatives. The published expanding 20-lag files reproduce the headline 65.15%. The code and holdout audit shows that the supplied rolling inputs contain the realized target. The Ridge code uses a different feature set. This comparison cannot establish that boosted trees outperform all the other architectures. Our corrected analysis covers a specified XGBoost configuration and transparent baselines. It does not rerun every network in the paper.

10. **[Preksha Shrestha, 2026, SSRN working paper](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7571618)** · Abstract. The paper compares domestic history with information derived from 27 foreign markets. The authors' reported Diebold–Mariano tests find no significant improvement over domestic inputs across the foreign specifications, with all p-values above 0.13. This gives low priority to a large basket of foreign closes. A future test should use the last foreign quote available at the Nepal decision time, including holiday differences.

11. **[Rajesh Basnet, 2026, undergraduate study on SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7044738)** · Abstract. The study reports walk-forward comparisons of linear regression, random forest, XGBoost and LightGBM, including liquid banks and hydropower shares during 2015–25. Its best reported index configuration reached 51.4% directional accuracy with out-of-sample R² of −0.045. The reported simulation deteriorated sharply with costs. This is exploratory evidence, with limited sector coverage and no independent replication here.

#### Trading rules and stock selection

12. **[Arun Krishna Lama, 2023, The Journal of Economic Concerns](https://www.nepjol.info/index.php/tjec/article/download/62313/47071/183468)** · Text. The paper tests moving average, RSI and MACD rules separately and together on 75 shares and a longer index history. The return tables use different windows. After trading costs the rules did not consistently beat buy and hold. This is a useful warning about using a fixed RSI or crossover threshold as a standalone trade. A continuous indicator may still help a probability model when assessed on the same dates as its control.

13. **[Dipendra Karki, Rewan Kumar Dahal and coauthors, 2026, Cogent Economics & Finance](https://www.tandfonline.com/doi/full/10.1080/23322039.2026.2738319)** · Text. The authors study 329 value-weighted portfolios during 2014–25, choosing one winner in each of nine sectors each quarter. They report a stronger premium around a six-month holding period, weaker long-horizon evidence and an average gross annual market-adjusted return of 15.6%. Their cost sensitivities use assumed annual burdens. Portfolio overlap and the ability to fill selected winners require separate tests. A quarterly cross-sectional portfolio premium can coexist with little ability to predict tomorrow's index direction.

### Six international studies and what to borrow

| Study | Finding and implication for NEPSE |
|---|---|
| [Lo, Mamaysky and Wang, 2000](https://www.nber.org/papers/w7613) · Abstract | Automated pattern recognition on US equities found different return distributions conditional on some patterns. Fix a mathematical definition, confirmation date and forecast horizon before scoring any chart pattern. |
| [Sullivan, Timmermann and White, 1999](https://onlinelibrary.wiley.com/doi/10.1111/0022-1082.00163) · Text | A broad search across trading rules changes the inference for the best rule. Their follow-up period challenged earlier results. Keep every attempted variant in a research log and reserve a final period. |
| [Bajgrowicz and Scaillet, 2012](https://www.sciencedirect.com/science/article/pii/S0304405X1200116X) · Abstract | Historical technical-rule performance was vulnerable to even small costs. Measure turnover and apply the actual cost model at the chosen position size. |
| [Fischer and Krauss, 2018](https://doi.org/10.1016/j.ejor.2017.11.054) · Abstract | LSTM outperformed several classifiers in their historical S&P 500 experiment. From 2010, performance after costs fluctuated around zero. Always show subperiods and preserve a later evaluation. |
| [Gu, Kelly and Xiu, 2020](https://academic.oup.com/rfs/article/33/5/2223/5758276) · Text | Nonlinear models improved monthly stock return forecasts, with reported stock-level out-of-sample R² around 0.33%–0.40% for trees and networks. Nonlinear interactions merit testing with strong linear baselines. Those fractions are explained squared-error improvements, unrelated to hit rates. |
| [Poh et al., 2020, preprint](https://arxiv.org/abs/2012.07149) · Abstract | Their cross-sectional momentum study trains models on relative ordering. The corresponding NEPSE experiment would compare a ranker to simple reversal, sector momentum and the existing probability spread on identical issuers and origin dates. |

### What would change the conclusion?

The most informative evidence would be prospective stock ranks and signed forecasts recorded before the next session, including untradeable and unresolved names. A large, independent improvement after the opening gap and all costs would be more persuasive than a higher percentage on an already studied window. Chronological validation alone cannot fix a present-day directory, a late filing assigned to its accounting period, an indicator that uses the target close or a parameter chosen after reviewing test scores.

## 7. Minimum standard for new evidence

**Data provenance.** Use the [pinned 17 December archive](https://github.com/binayabaral/nepal-market-data/tree/0430bf42ea16e0cfb3b4011a06518963fc80ce5b) and distinguish it from the [18 December market source](https://github.com/binayabaral/nepal-market-data/tree/f7f22c37aa10a71cf36dbd57e1d2acfe88f91b1e). The first archive ZIP used for the sector study had SHA-256 digest `a506373bc50e5112e3452693d19b1b3b3f5e041ed9e832d80a02d8ba1db03e93`. Track corrections and publication times.

The 18 December 2026 market build at 16:40:30 Nepal time covers 285 shares. A public YONEPSE archive commit dated 16:05:18 Nepal time supplies 297 company disclosures and 25 exchange messages for 162 symbols over the prior 30 calendar days. Twenty symbols have a price adjustment notice. The gap between the commit and market build means late announcements may be missing.

### Source and timing

The pinned inputs are [company disclosures](https://raw.githubusercontent.com/Shubhamnpk/yonepse/2cb294a3f2b4911b97d0d0bf98ec294d49eb2f03/data/notify/disclosures.json), [exchange notices](https://raw.githubusercontent.com/Shubhamnpk/yonepse/2cb294a3f2b4911b97d0d0bf98ec294d49eb2f03/data/notify/exchange_messages.json) and [financial filings](https://raw.githubusercontent.com/Shubhamnpk/yonepse/2cb294a3f2b4911b97d0d0bf98ec294d49eb2f03/data/company/financials.json). This third-party archive may contain omissions, backfills or revisions. The observed timestamp is the repository commit time. Actual public availability may differ.

Match the supplied symbol exactly. Require a publication timestamp at or before the commit and a commit at or before the build. Interpret timezone-free timestamps in Nepal time. Deduplicate by feed and notice ID and sort newest first. Show the original headline as plain text. Links point to exchange attachments when available or the archived feed. Attachment contents and availability have not been independently verified.

Use this frozen context only for paper signals issued at or after the cutoff on the matching market snapshot. Hide it in earlier replay. The output records source and market SHA-256 hashes. Rebuild on each new snapshot. Empty results indicate no matching records in the archive.

### Independent validation checklist

1. Reconstruct tradable shares at each origin including mergers, delistings and suspensions. Preserve first-seen disclosures. Account for when bonus, rights and dividend adjustments became effective.
2. Freeze the model, rule, horizon selection, evaluation window, baselines and success threshold before examining fresh outcomes. Preserve unsuccessful variants. Prior periods here informed research choices.
3. Train only with resolved outcomes. At close t a 20-session position bought at the next open resolves at t + 21. Apply the same cutoff across companies. Test whether changing future prices or notices changes earlier forecasts.
4. Decide eligibility and ranking before looking for a fill. Compare at equal coverage, capital and risk. Do not replace blocked positions with hindsight. Simulate delays, partial fills, unavailable exits, settlement, taxes and actual portfolio constraints.
5. Measure net wealth, risk, household shortfalls, drawdown, turnover, missed opportunities, calibration and coverage. Compare equal dates and preserve within-date dependence. Report non-overlapping results, uncertainty and weak market periods.
6. Explain whether outcomes improve after higher costs and realistic data gaps. Keep paper evidence distinct from prospective, timestamped decisions. A high accuracy score alone is insufficient.

**Scope of this file.** The brief includes aggregate project evidence, designs, sources and a fictional example. Raw market data, private records, source code and fitted models are excluded. Exact replication would require the underlying scripts and dated inputs. Link any new sources, label assumptions and identify which results you independently reproduced.

**Closing question.** What single experiment would most change the answer to “Should I invest in this share, and for how long?”
