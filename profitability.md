# Can NEPSE forecasts pay for trading?

**Verdict · Keep V5 in paper trading.** Five stock screens failed to establish an advantage over buying the eligible group. Trading costs erased the average gain for every screen at ten shares. The simulator overestimated how often trades made money in the period tested. Use its range to explore losses. There is no reliable profit target from these tests.

This research update uses a frozen 17 December 2026 stock snapshot. The app's daily data can change independently. The historical experiments below answer three different questions. Forecasting the index, estimating a company's price range and profiting from a trade each require their own test.

## 1. What did a stock picker earn?

We took 76 decisions between 1 January 2019 and the last exit on 17 November 2026. At each close we ranked eligible companies, selected the best tenth under each rule and attempted to buy at the next open. We compared the changes through the open 20 sessions later. Percentages are **average returns per resolved cycle**, with stocks weighted equally inside a cycle. These are research comparisons, without a fixed portfolio budget or reinvestment.

| Rule | Before costs | Net 100 shares | Net 10 shares | Net 100 under stress | Scored / chosen |
|:--|--:|--:|--:|--:|--:|
| All eligible | +2.29% | +0.45% | −0.76% | −0.12% | 9,940 / 11,574 |
| Recent winners | +2.14% | +0.25% | −0.76% | −0.32% | 1,010 / 1,188 |
| Recent losers | +2.11% | +0.24% | −0.97% | −0.33% | 1,002 / 1,188 |
| Low volatility | +1.92% | +0.27% | −0.87% | −0.31% | 997 / 1,188 |
| Near recent high | +2.07% | +0.26% | −0.89% | −0.31% | 989 / 1,188 |
| Turnover surge | +1.70% | −0.16% | −1.36% | −0.73% | 996 / 1,188 |

**Why a positive average can mislead.** The all-eligible comparator at 100 shares gained 0.45% on average, yet its median cycle lost 1.15%. Only 43.4% of cycles made money. The worst lost 19.30%. The average fell from +1.42% before 2023 to −0.52% from 2023 onward. Cash at zero would have beaten that later result. Larger purchases spread fixed charges across more shares while exposing more money to loss.

### How much confidence should we have?

The next table uses the **74 common dates** on which every rule had a measurable outcome. It subtracts the all-eligible return on the same date, so differences can diverge from subtracting the first table's averages. All differences and ranges are in percentage points. The last column is a sensitivity test added after the first run.

| Rule | Net advantage | Approximate 99% interval | Start offsets beating group |
|:--|--:|--:|--:|
| Recent winners | +0.005 | −1.34 to +1.36 | 20 / 23 |
| Recent losers | −0.248 | −1.59 to +1.20 | 1 / 23 |
| Low volatility | +0.092 | −1.54 to +1.56 | 3 / 23 |
| Near recent high | +0.088 | −0.90 to +1.09 | 17 / 23 |
| Turnover surge | −0.713 | −1.98 to +0.41 | 6 / 23 |

**Worth investigating next** — recent winners beat the group for 20 of 23 starting positions. Their median relative gain across offsets was 0.25 points, ranging from −0.64 to +0.95. These tests reuse the same market movements. They do not count as 23 independent confirmations. The original schedule's advantage was effectively zero and its interval includes losses. Relative outperformance can still lose money.

**Missing trades matter.** The all-eligible result excludes 1,634 selections with unreliable paths or fills. Assigning every unresolved selection a hypothetical 20% loss takes its average to −3.02%. This is a sensitivity scenario, neither a worst-case bound nor a claim about those shares. Delistings and suspensions could affect the results differently from dividends or price adjustments.

## 2. Can we trust a published prediction score?

[Malla et al., Table 1 and sections 3–4](https://arxiv.org/abs/2601.08896v1) reported 65.15% direction accuracy in one NEPSE index experiment. In the [published implementation](https://github.com/sahajrajmalla/nepse-xgboost-forecasting/blob/ea1c4add9d15ced071ee112f7f0d8f27eb2972ab/src/nepse_xgboost.py#L74-L89), rolling inputs include the return being predicted. Multiply the ten-day mean by ten and subtract the preceding nine returns. The remaining value is the answer. The earlier Desk audit verified the identity within rounding error. The code also scores changes in predicted returns differently from the paper's stated sign test.

We ran a separate controlled experiment on the authors' processed series. The only difference between the first two rows is when the rolling indicators become available. Both use the same gradient boosting settings and the same 1,275 later observations from 25 February 2020 to 10 November 2025.

| Index model | Correct direction | Mean absolute error in basis points |
|:--|--:|--:|
| Same-day inputs, invalid for forecasting | 868 / 1,275 · 68.08% | 96.25 |
| Inputs shifted to previous day | 739 / 1,275 · 57.96% | 108.23 |
| Twenty past returns alone | 739 / 1,275 · 57.96% | 108.85 |
| Repeat previous return | 727 / 1,275 · 57.02% | 145.75 |
| Predict no price change | — | 109.31 |

**The timing fix removed 129 correct calls.** With past-only inputs, rolling indicators added zero correct calls in aggregate versus lags alone. The advantage over repeating the previous sign was 12 calls, or 0.94 points. An exploratory 95% paired interval ran from −0.55 to +2.43 points. Predicting zero had slightly larger magnitude error. These are index results. They do not tell us which stock to buy.

This diagnostic uses scikit-learn histogram boosting rather than the authors' XGBoost model. It cannot establish their exact corrected score. Each fit uses only preceding rows, expands every 100 rows and predicts the following block. Direction is the sign of log return, with zero a separate class. A basis point is 0.01 percentage point. The interval uses 5,000 circular resamples of 20 adjacent days. The last 20% of the sample had already been studied publicly, limiting its value as fresh evidence.

## 3. How well did the simulator perform?

A useful range can coexist with a weak trading signal. V5 draws blocks of past daily moves and removes average price drift. Large gains can pull the average up even when the typical path ends down. Over 60 sessions its median pointed upward in just 0.7% of cases, while 29.2% of observed closes rose. A rule that always predicted a decline scored slightly higher at every tested horizon.

| Sessions | Scored / issued | Median direction hits | Always down | Inside 80% band | Simulated profit frequency | Observed after costs |
|:--|--:|--:|--:|--:|--:|--:|
| 5 | 15,398 / 15,727 | 58.5% | 59.6% | 82.8% | 23.3% | 20.0% |
| 20 | 3,605 / 3,904 | 61.2% | 61.6% | 87.9% | 34.8% | 23.8% |
| 60 | 1,013 / 1,291 | 70.2% | 70.7% | 89.5% | 39.0% | 23.1% |

**Example** — the 20-session model suggested about 35 profitable outcomes per 100. Comparable historical closes produced about 24. The observed difference is an average over that period. Subtracting 11 points from every future forecast would assume this bias never changes.

The simulator’s average absolute price error, measured as a percentage of starting price, was 3.26%, 5.58% and 9.25% at 5, 20 and 60 sessions. Keeping the last close unchanged gave 3.18%, 5.71% and 10.14%. The longer horizons improved on this measure, though the 60-session test contained only five windows. The 5- and 20-session tests had 60 and 15 windows.

Each start date gets equal weight after averaging its eligible shares. The center is the median of 2,048 paths drawn from earlier five-session blocks. Their expected mean stays at the starting price by design. Direction counts exact ties separately. The 10th–90th percentile bands averaged 12.3%, 26.0% and 44.6% of starting price in width.

In a hypothetical purchase of ten shares per example, the estimated chances of a positive return averaged 23.3%, 34.8% and 39.0%. Historical frequencies were 20.0%, 23.8% and 23.1%. Both calculations use the sandbox fees, 0.2% slippage per side and 10% assumed gains tax. They assume access to the signal close and omit execution constraints and dividends. These figures cannot establish executable profits.

### Sample and missing outcomes

From 12 August 2025 through 17 December 2026 the windows spanned 5–16, 28–46 and 88–111 calendar days. Changes do not overlap within each horizon. Horizons reuse dates, and companies share market shocks. Five long windows provide little independent evidence.

The frozen archive contains 285 names selected retrospectively. Missing initial prices or insufficient history prevented 1,373, 371 and 134 forecasts. After issuance, missing bars excluded 196, 168 and 148 cases. Price discontinuities or invalid records excluded another 133, 131 and 130. These exclusions, surviving listings and possible revisions can bias results.

## 4. Technical trading evidence

**A durable advantage after costs remains unproven.** The strongest direct evidence here comes from 75 individual stocks. Two other studies simulated trading the NEPSE index. All three report historical simulations. None verifies realized account returns, a calibrated probability of a share rising tomorrow, or performance on a prospectively reserved period. A low error in predicting a price level can still accompany an incorrect direction.

### Individual shares and costs

[Arun Krishna Lama (2023), *Empirical Investigation of Abnormal Returns through Technical Analysis in the Nepalese Stock Market*](https://www.nepjol.info/index.php/tjec/article/download/62313/47071#page=6), Table 1, pp. 42–43.

A combined moving average, MACD and RSI rule averaged **12.63% compound annual growth against 16.06% for buy-and-hold** across 75 stocks through March 2023. The gap reversed in the later 2016–March 2023 period, with 9.80% against 5.51%. Section 3.3 gives November 2010 as the start, while §3.4 says November 2011. The sample excludes stocks trading on fewer than 80% of open days.

The study assumes 0.40% costs per side and 5% tax on profitable trades, uses the signal day’s close for purchases and ignores settlement delays. Its [cost-inclusive bootstrap](https://www.nepjol.info/index.php/tjec/article/download/62313/47071#page=9) of an equal-weight portfolio gives p = 0.0573 (Figure 4). That test differs from both the individual-stock average and the earlier daily tests excluding costs. Their differences cannot be attributed solely to fees.

### Index returns and trade accuracy

[Karki, Dahal, Bhattarai, Balla and Lama (2023), *Performance Evaluation of Technical Analysis in the Nepalese Stock Market*](https://www.nepjol.info/index.php/qjmss/article/download/56295/42365#page=10), Tables 1–2 and 8, pp. 78–79 and 82.

For 1 September 2012 to 31 August 2022, the NEPSE stochastic oscillator simulation returned 44.00% annualized against 16.09% for buy-and-hold, despite winning only 47.40% of 327 trades. Trade wins measure entire holding periods. In 500 random-walk simulations the authors found a significant buy–sell spread, while the separate buy and sell tests against the unconditional mean were insignificant (p = 0.54 and 0.95). The study gives no reproducible all-in cost schedule or evidence of individual share fills.

### Momentum and sensitivity to assumptions

[Prince Poudel and Sandip Paudel (2025), *Quantitative Trading Strategy, Backtesting, and Performance Analysis Using Python*](https://www.nepjol.info/index.php/qjmss/article/download/87782/67084#page=11), Tables 1 and 5, pp. 229 and 231.

The full-period index simulation combined momentum and mean reversion. Annual growth was **14.38% against 11.47%** for buy-and-hold. Changing several parameters together reduced it to **9.91%**, below the benchmark. Methods report 6,298 daily observations from July 1997 through March 2025, although the discussion ends in December 2024. The 0.25% exit adjustment omits a complete Nepal fee and tax model. Resampling the same trades cannot establish performance in a later market.

## 5. Machine learning and news

**The studies reviewed leave this open.** Some report useful signals. No paper here establishes that an individual share forecast produces repeatable gains above a comparable portfolio after realistic costs. Price errors, direction scores and portfolio returns answer different questions.

### Individual shares

**News and direction.** [Luitel et al. (2025), pp. 44–47, Table 1](https://www.nepjol.info/index.php/jhcoe/article/download/91511/69655#page=4) report **76.5% directional accuracy** for a hybrid model on Nepal Finance Ltd. The cleaner comparisons add sentiment to the same model. LSTM improves from 69.0% to 74.2% and XGBoost from 70.5% to 75.1%. There is no technical-only hybrid row. The lowest price MSE belongs to sentiment XGBoost (0.0148), ahead of the hybrid (0.0154).

The paper reports about 200 trading days from July 2024 through January 2025 and a chronological 70/15/15 split. Counting distinct dates from 1 July through 31 January gives **133** in both the [NFS series](https://raw.githubusercontent.com/binayabaral/nepal-market-data/f7f22c37aa10a71cf36dbd57e1d2acfe88f91b1e/data/nepse/NFS.csv) and [index series](https://raw.githubusercontent.com/binayabaral/nepal-market-data/f7f22c37aa10a71cf36dbd57e1d2acfe88f91b1e/data/nepse/NEPSE_INDEX.csv) in one independent archive. Even a full Sunday–Thursday calendar allows 154 dates before holidays. Fifteen percent of 133 is about 20 days. The 58,531 records include individual trades. The authors need to clarify the actual test dates, scoring unit, horizon and headline cutoff before anyone can interpret 76.5% as daily accuracy. Their five-day illustration in §4.6 supplies no realized results.

**News and price levels.** [Mishra (2026), pp. 160–162, Tables 1–2](https://www.nepjol.info/index.php/jbssr/article/download/99012/74896#page=5) studies PCBL, ADBL and NABIL. Adding FinBERT news lowers GRU price RMSE from 0.006085 to 0.005484 (9.9%), while LSTM worsens from 0.006251 to 0.008455 and TCN from 0.033819 to 0.054575. The GRU's R² of 0.998848 measures price fit. The paper omits dates, test size, a last-close comparison and directional scores. The timing of normalization, imputation and wavelet processing remains unclear. These steps must use only data available at forecast time.

**Bank prices and economic releases.** [S. B. Karki (2025), pp. 72–73 and 76–77, Tables III and V](https://doi.org/10.26821/ijshre.13.10.2025.131009) describes 19 banks in 2019–2024 but reports results for 13. Test RMSE is 14.0098 for TimesNet, 16.6454 for Transformer and 17.5474 for LSTM. The author uses a subset of the test data for validation and interpolates monthly inflation and interest rates using cubic splines. This risks using future releases to estimate past values. The two reported p-values of 0.0312 each exceed 0.0167 under a simple correction for three pairwise comparisons. The study provides no last-price benchmark or net returns.

**Graph models.** [Bajracharya et al. (2025), pp. 24–33, Figures 6–11](https://www.nepjol.info/index.php/jonc/article/download/89049/67694) describe 133 firms through January 2024. Closing prices determine graph connections and their weights. The paper offers selected plots without a dated holdout or numerical directional comparison. A replication should rebuild each graph using only earlier prices and check that changing later closes leaves all earlier forecasts unchanged.

### Aggregate index

[Dahal, Gupta and Pokhrel (2024), §§5.2–5.5, Tables 8–9](https://www.mdpi.com/2225-1146/12/2/16) define a rise against all other days. Their 2019–2023 description conflicts with a reference to 2024 after Eq. 7. Given one unweighted 227-day test, the rounded TextBlob random forest scores imply 34 of 98 rises and 118 of 129 non-rises identified. That gives **66.96% accuracy, 63.08% balanced accuracy** and 56.83% for always predicting a non-rise. Logistic regression got just one fewer case right. The VADER random forest scored 48.46%. Weekend headlines require a forecast issued after those items appeared. The chronology of scaling and ten-fold tuning needs verification.


## 6. What would change the verdict?

1. **Test one idea prospectively.** Freeze the 20-session recent-winners rule and its trading calendar before observing more results. Enter dated forecasts in an append-only record. Keep rejected trades and changes to source data. Score all eligible decisions. Use cash, the same eligible group and a separately held low-turnover portfolio as benchmarks.
2. **Record what could actually trade.** Capture time-stamped quotes, spread, executable depth, auction fills and rejected orders. Reconcile splits, bonus and rights issues, mergers, suspensions, dividends and delisted stocks against official announcements. Use the fee schedule, tax status and settlement rules in force on the date. Prevent use of unsettled cash.
3. **Evaluate uncertainty.** Require a positive lower 95% bound for paired excess net return after stressed costs, with acceptable drawdown, before considering a real-money trial. Set the review date, risk limit and required sample size in advance. Using the current 74-date momentum series as a rough guide, an advantage of a few tenths of a point is small relative to observed uncertainty. More simulated paths alone cannot fix that.
4. **Separate prediction from execution.** Test the incremental effect of news using original publication timestamps and a price-only control. Compare predicted percentages with actual frequencies on later dates. Keep the current simulator as a range calculator until calibration improves.

### Research notes and reproducibility

This is a targeted review, with six additions to the [earlier 11-study library](#studies). We prioritized accessible original tables, Nepal-specific samples, defined targets and test dates, comparisons and costs. Coverage is incomplete. Positive results may be published more often. Model comparisons from other markets cannot establish a NEPSE trading advantage. For methodological context see [Sullivan, Timmermann and White on data snooping](https://doi.org/10.1111/0022-1082.00163) and [Gu, Kelly and Xiu on out-of-sample machine learning for asset prices](https://doi.org/10.1093/rfs/hhaa009).

**Stock experiment.** The [pinned history](https://github.com/binayabaral/nepal-market-data/tree/0430bf42ea16e0cfb3b4011a06518963fc80ce5b) is a community archive. The 285-symbol directory at the cutoff introduces survivorship bias. Beginning in 2019, step 23 trading dates. Require 21 continuous valid bars, median turnover over the last 20 of at least NPR 1 million and 20 eligible firms. Rank on 20-day change, negative five-day change, negative 20-day standard deviation of daily returns, latest turnover divided by its 20-day median or close divided by the highest of 21 closes. Round group size up and break ties alphabetically. Failed observations are never replaced. Require positive valid bars and daily changes consistent with reported changes within 0.02 percentage point through exit. Entry and exit require at least 1,000 shares traded during the day and a nonzero range. These checks look ahead for scoring only and cannot prove opening fills. There is no dividend adjustment.

**Costs.** Each hypothetical buy and sale incurs the Desk's assumed commission of 0.24–0.36% depending on value, NPR 10 minimum, plus 0.015% and NPR 25 per side. Use 10% tax on positive gross gains and 0.2% adverse slippage each way, increased to 0.5% under stress. These fixed research assumptions may differ from actual charges and historic law. The full group also turns over every cycle, unlike buy-and-hold. The pure cash benchmark assumes zero interest.

**Uncertainty.** Equal date weighting prevents dates with more firms dominating. Circular bootstrap draws use three consecutive decision dates per block and 20,000 repetitions, with 99% intervals for each of five paired comparisons to target 95% family coverage. This addresses the five planned screens only. Earlier experiments, the chosen block size, missing data and the additional offset analysis limit inference. The design was recorded before this extension's first scores, after prior V5 research. No external preregistration or untouched live sample was available.

**Replication.** Download the [research kit](research-kit.zip). From its extracted root install requirements.txt, then run the commands below with Python, Node 18+ and curl. Both external files are fingerprinted. The kit contains the full results, per-date selections, missing symbols, alternate offsets, source hashes and methods. To regenerate the report fragment use Pandoc with GFM input and HTML output on profitability.md.

```
curl -fL https://codeload.github.com/binayabaral/nepal-market-data/zip/0430bf42ea16e0cfb3b4011a06518963fc80ce5b -o history.zip
curl -fL https://raw.githubusercontent.com/sahajrajmalla/nepse-xgboost-forecasting/ea1c4add9d15ced071ee112f7f0d8f27eb2972ab/results/nepse_xgboost_final/processed/nepse_processed_lag_20.csv -o lag20
python profit_audit.py history.zip lag20
node verify_paths.js
```
