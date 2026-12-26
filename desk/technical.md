# Reading the NEPSE history charts

These measurements describe recorded daily prices and volumes. They cannot establish what a share will do next. Several indicators use the same closes, so agreement between them does not count as independent evidence.

## What each value means

A session is one date in the NEPSE index calendar. Counts below start again after every break in a share’s history. Each calculation includes the selected close unless the row explicitly says “prior”.

| Measurement | Earliest bar | Meaning |
|---|---:|---|
| Opening gap | 2 | Percentage difference between this open and the previous close. |
| On-balance volume (OBV) | 1 | Starts at zero. Add the day’s share volume if the close rose, subtract it if it fell, and leave the total unchanged on a tie. The starting date affects the total. |
| Fast stochastic %K | 14 | Position of the close between the lowest low and highest high over 14 bars, scaled to 0–100. A flat range has no defined position. |
| Fast stochastic %D | 16 | Mean of the last three valid, consecutive %K values. |
| Directional indicators (+DI and −DI) | 15 | Directional movement relative to the share’s trading range, smoothed over 14 changes. Defined below. |
| Average Directional Index (ADX) | 28 | Smoothed imbalance between +DI and −DI. A large value can occur during either a rise or a decline. |
| Rolling volume-weighted price | 20 | Sum of each day’s typical price times traded quantity, divided by total quantity. Typical price is (high + low + close) / 3. This is an approximation from daily bars. Exact intraday VWAP would require transaction-level records. |
| Chaikin money flow (CMF) | 20 | Volume-weighted mean of (2 × close − high − low) / (high − low). Single-price bars contribute zero to the numerator. A positive value means closes tended toward the high on volume-weighted days. |
| Volume trend | 20 | Mean shares traded in the last five sessions divided by the prior fifteen-session mean. |
| Signed volume share | 21 | Change in OBV across 20 changes divided by volume during those changes. The chart shows a percentage. |
| True range ratio | 21 | The five-session average true range divided by its 20-session average. Above one means the recent trading ranges expanded. |
| Current drawdown | 20 | Percentage difference between the current close and the highest close over the last 20 sessions. A value of −4 means 4% below that peak. This is distinct from the maximum loss anywhere in the window. |
| Prior range and relative volume | 21 | Highest high and lowest low in the previous 20 bars. Current volume divided by mean volume in those same prior bars. A ratio of 1.5 means 50% more volume than that average. |
| Relative return | 21 | Percentage change in the share-to-NEPSE price ratio across 20 intervals. This differs from subtracting two percentage changes. |
| Daily volatility | 21 | Sample standard deviation of 20 daily percentage returns, with divisor 19. Expressed in percentage points per session, without annualization. |
| Beta and correlation | 21 | Beta is the covariance of share and index returns divided by the variance of index returns. Correlation divides covariance by both standard deviations. Both use the same 20 paired daily returns. Twenty observations give a short, noisy estimate. |
| Confirmed local extrema | 5 | A high must exceed each high on the two sessions before it and the two sessions after it. Lows use the reverse comparison. Equal values do not qualify. The chart can first report the event two sessions later. |

### Directional movement

Upward movement is the increase in the high. Downward movement is the decrease in the low. Only the larger positive movement counts. Equal movements contribute zero to both sides. A tolerance of eight times JavaScript’s machine epsilon times the larger high prevents decimal rounding from breaking ties.

True range is the larger of today’s high and yesterday’s close minus the smaller of today’s low and yesterday’s close. The first 14 changes seed Wilder’s averages of true range and each movement. Later averages equal (13 × previous average + new observation) / 14. Each DI equals 100 times smoothed movement divided by smoothed true range. DX equals 100 times the absolute difference between the two DI values divided by their sum. A zero denominator gives zero for this directional family. The first ADX averages 14 DX values. Subsequent values use Wilder’s smoothing. Seed conventions can cause early values to differ between chart providers.

### Interpreting breaks and missing information

A restart occurs when the input marks a break, the session number skips, or a bar follows invalid prices or volume. The supplied data loader omits zero-volume rows. If the library receives one directly, it flags that row. The upstream engine marks a break if the percentage change implied by consecutive closes differs from the source’s percentage by more than 0.020000001 percentage points. This warns about a possible changed reference price or data error. It does not prove that a corporate action occurred.

All rolling calculations, OBV and comparisons with earlier extrema restart together. An absent index close removes the three market comparisons until 21 consecutive paired closes are available. Other share measurements continue. An undefined ratio or insufficient history produces an empty reading. If the index return has no variation, beta and correlation are undefined. If only the share has constant returns, beta is zero and correlation is undefined.

## Interface and verification

Expert view draws both sides of the 20-day channel from each bar's prior high and low. Use the arrow keys or pointer to compare a close against the range known before that session. The readout reports distance outside the channel, trading volume relative to the same 20 bars, and CMF. The lower chart can also show relative volume, CMF or 20-session return versus NEPSE. The export includes the channel and all four new measurements.

The Python predictors and browser share a numerical fixture. A flat stochastic window gives the predictor a neutral midpoint. A flat true range gives it a neutral ratio of one. The browser leaves both undefined values blank. The model uses the log of the volume trend and the unscaled signed volume fraction.

`Technical.analyze(x, tape)` reads only `x.bars` and `tape.index`. The result contains `series`, aligned one-to-one with the input bars, and `summary`, which is the last point or null. Each point has its absolute session ID `day`, contiguous count `n`, `broken`, `quality`, and the values named in `technical.js`. A pivot records the original day and its later confirmation day. Price and RSI changes compare the current extremum with the last confirmed extremum of the same kind. RSI comes from the source bar and requires 14 previous changes. No historical point is edited on confirmation.

Run `node test_technical.js` with Node 18 or later for numerical examples, first valid dates, zero and missing data, breaks, decimal movement ties and browser loading. The suite mutates later bars and index levels, then verifies that earlier observations match the corresponding truncated series.

Run `node test_technical.js --archive /path/to/market.zip` with Python 3.11 or later to include the original CSV comparison. The archive must match the SHA-256 digest in `market.json`. Omitting the path uses the local workspace cache. Tests read local files only.

For the 16 December 2026 snapshot, the independent checks matched 94,573 retained daily records across 285 shares and 6,753 index dates against the [source archive revision](https://github.com/binayabaral/nepal-market-data/tree/1a11e5ee2f43eff4508de1fdc439b75a07dd32aa). The test checked 406 restarts and the dates and prices of 24,914 reported extrema. A separate decimal implementation compared 12,878 results at 826 share-date observations, covering each segment’s 28th bar and each share’s final available bar. Numeric differences were below 0.00000001. These tests check consistency with a third-party archive. They cannot certify completeness, price adjustment policy or the timing of original publication.

## Method references

- J. Welles Wilder Jr., *New Concepts in Technical Trading Systems* (1978), directional movement. See also [TA-Lib’s ADX reference implementation](https://github.com/TA-Lib/ta-lib/blob/main/src/ta_func/ta_ADX.c).
- [Fidelity’s fast stochastic definition](https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/fast-stochastic) and [TA-Lib’s OBV implementation](https://github.com/TA-Lib/ta-lib/blob/main/src/ta_func/ta_OBV.c). This library anchors OBV at zero after each restart.
- [Technical Analysis Library in Python, volume calculations](https://github.com/bukosabino/ta/blob/master/ta/volume.py), rolling typical-price approximation.
- [TA-Lib beta](https://github.com/TA-Lib/ta-lib/blob/main/src/ta_func/ta_BETA.c) and [correlation](https://github.com/TA-Lib/ta-lib/blob/main/src/ta_func/ta_CORREL.c). The NEPSE index is the explanatory variable here.
