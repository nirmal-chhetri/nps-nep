# What can we predict on NEPSE?

> **Archive note.** This report covers the earlier prediction audits. The [research summary](../../RESEARCH.md) and [final portfolio test](final/README.md) record the decision to end the project.

**23 December 2026 · Historical research for NEPSE Desk**

The strongest finding for the Desk is that the chart model **separates stronger and weaker shares at the next close**, but most of the difference emerges before the next open. The evidence for predicting the whole index is weaker. On the latest 255 index dates, XGBoost with chart indicators got 132 directions right. Simply repeating yesterday's direction got 135.

I recommend keeping the chart model as a research ranking tool, measuring its missed rises explicitly and testing a separate forecast for returns that begin at a possible entry price. These results do not establish profitable execution. No production model, displayed probability or trading rule changed in this study.

[Review of 13 Nepal studies and six international studies](literature.md) · [Index results](index_audit.json) · [Stock results](share_audit.json) · [Reproduction](#reproduction)

![Accuracy differences versus persistence and opening versus session return spreads](results.svg)

## Three different prediction tasks

| Question at today's close | Target | Appropriate comparison |
|---|---|---|
| Which way will the index move? | Sign of the next change in log index level | Historical majority and yesterday's sign |
| Which stocks are more likely to rise? | Down, unchanged or up at the next index close, conditional on a comparable price | Historical class frequencies, simple rankings and the previous blend |
| Can a position earn a net profit? | Return from a possible entry to a later exit, including costs and missing exits | Same-date alternatives with identical execution assumptions |

A model can do well on one question and poorly on another. A high score for predicted closing **levels** is especially easy to misread. Copying the prior close gives a price R² of 0.9938 on the published test dates, without predicting a single change.

## Why the published score changes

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

## Index experiment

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

### Design and limits

- The audit uses 6,373 processed rows from the authors. Dropping one row to shift indicators leaves 5,097 initial training rows before the original test dates. Independent calculations from closing prices reproduce the shifted features wherever the file has enough preceding prices. For the later sample I trained from the Desk's [own history](../vintage.json) with 6,478 initial training rows. I did not join incompatible closing levels across feeds. The extension begins after the public prediction file ends, before the preprint was released. All tests are retrospective.
- Features comprise the previous 20 log returns, 5- and 20-session sample standard deviations, a 10-session mean and RSI from 14 simple price changes. I kept the authors' duplicate 20-session volatility column for the matched XGBoost experiment. It adds no new observation. Linear models use one copy. There were no exact zero test returns. For logistic fitting, historical ties count as non-rises.
- Training expands every 20 sessions with updated daily features. This differs from the authors' daily refit. I transferred their [fixed parameters](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/6b3701b80b2115290f79ea924df92f4b8a425734/results/nepse_xgboost_final/models/best_params_expanding_lag20.json), including 730 trees and depth 9, with two CPU threads. These settings were selected under the original flawed inputs. I did not retune for the corrected inputs. Ridge uses penalty 100 and logistic regression C = 0.1 with training-only standardization. AR(1) includes an intercept.
- The return sign is scored directly. Balanced accuracy averages the up and down recalls. Return R² relative to zero is one minus the ratio of squared errors to squared actual returns. Brier loss is mean squared probability error for binary predictions. Smaller losses are better.
- Differences use 5,000 paired circular bootstrap draws of contiguous dates, seed 20261223. Index intervals use 20-date blocks with 10 and 40 in the saved results. The conclusions for the primary index comparison persist at all three lengths. Intervals are descriptive percentiles conditional on observed forecasts. They omit training, feed revision and model-selection uncertainty. There is no correction for all exploratory comparisons.

## What the stock chart model gets right and misses

I re-scored the [Desk's saved chart probabilities](../out.json) on the [matching market snapshot](../../desk/market.json). The 100 target sessions run from 13 July through 18 December 2026. Of 26,502 mature forecasts, 26,448 had a comparable close and 54 did not. The last origin with pending outcomes is excluded. These forecasts were reconstructed historically and the chart features were explored on this period.

**Equal weight per target date.** The model achieved 58.01% three-way accuracy versus 54.26% for always down, 46.47% for repeating the stock's last direction and 46.93% for reversing it. Its difference from always down was +3.75 points with a paired interval of +1.04 to +6.82. The [previous blend](../README.md) was a tougher control at 57.51%. That difference includes zero in its interval.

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

### How much of the ranking signal remains after the open?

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

Intervals use paired 10-date blocks, with 5 and 20 in [the full results](share_audit.json). The overnight and session split is a price diagnostic. It assumes no ability to enter at yesterday's close, obtain an opening fill, sell on the same day or short the bottom group. It does not deduct costs. The [data rules](../protocol.md) screen discontinuities but cannot recover historical membership, every corporate action, contemporaneous availability or the order book. Surviving issuers and shared market moves limit inference. The 26,448 observations share just 100 target dates.

## Decision for the next research cycle

The [older seven-window comparison](../README.md) found 53.75% next-close accuracy for the chart blend versus 53.20% for its predecessor. The [20-session net model](../v6model.md) scored 60.88% versus 60.90% for its baseline and flagged only 37 of 166,800 cases above the profit threshold. Its selected top tenth averaged −0.30% after modeled costs and −0.87% under stress, with many unscored exits. These are separate historical experiments with different labels. They give no basis for converting the current close ranking into a buy signal.

| Priority | Test to run on fresh observations | Decision criterion |
|---|---|---|
| 1. Stock selection | Freeze the existing ranking, simple reversal and a sector-relative ranker trained directly on a 20-session return from the next open. Apply the same issuer eligibility, costs, size and execution assumptions. | Require better net returns than reversal and the eligible universe, positive net performance under stress and transparent missing-exit sensitivity. Report turnover and drawdown. |
| 2. Direction and probability | Record every probability before the next session. Compare the current blend with a training-only recalibration and separate rise detector. Fix the coverage rule in advance. | Measure Brier loss, up-call precision and recall at equal coverage, class balance and reliability by sector and volatility. Reject gains obtained only by making fewer calls. |
| 3. Index | Keep persistence, historical frequency, zero change and lags-only XGBoost as controls. Evaluate one added feature family at a time. | Require better paired error and direction on later periods. Retain a record of unsuccessful trials. |
| 4. New information | Evaluate dated filings and first-seen local headlines separately. Estimate any volatility state with information available at the decision. | Admit a source only after an incremental comparison against the same price-only model with aligned publication times. |

For the next confirmatory comparison, choose the primary metric and one challenger before opening the evaluation window. Train only on matured data. Purge overlapping training labels at validation boundaries. Keep the same calendar for every stock, preserve failed forecasts and account for overlapping 20-session returns. Report non-overlapping portfolios as a sensitivity check. A paper's headline percentage or the best variant from this archive should never set a live accuracy expectation.

## Reproduction

The study uses Python 3.12, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0 and XGBoost 3.1.2. XGBoost is an optional research dependency installed in a separate ignored directory. No installed prediction service is required. From the repository root in PowerShell, with the project environment present, run

~~~powershell
uv pip install --target .venv/nepse-research --no-deps --python .venv\Scripts\python.exe xgboost==3.1.2
$env:PYTHONPATH = '.venv/nepse-research'
.venv\Scripts\python.exe -B -m forecast.research.index_audit
.venv\Scripts\python.exe -B -m forecast.research.share_audit
.venv\Scripts\python.exe -B -m unittest forecast.research.test_audits
~~~

[index_audit.py](index_audit.py) reads three public CSV/JSON files at [the pinned revision](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/tree/6b3701b80b2115290f79ea924df92f4b8a425734/results/nepse_xgboost_final) and verifies Git blob identifiers. It runs no third-party scripts or saved model objects. For the offline route used here, append `--source .venv/nepse-research/source` to the index command. That local cache contains the processed 20-lag CSV, expanding 20-lag forecast CSV and matching parameter JSON. It is excluded from Git. A fresh checkout requires the download or those three files in a flat directory.

[share_audit.py](share_audit.py) reads the existing chart forecast and matching Desk data. Each script rewrites its own JSON report. The results include snapshot hashes, per-period comparisons and alternative block lengths. Keep the original input snapshots to reproduce this edition. A future refresh of the project data can change the results. [Offline tests](test_audits.py) check forecast timing, target reconstruction, metrics, ranking and aggregation.
