# V6 chart model and earlier comparison

## Results for the revised 20-session model

The average size of the return error fell by 0.27 percentage points relative to the first V6 model. The 95% date-block interval for this improvement was 0.05 to 0.49 points. The historical profit classification still trailed the simple baseline. The model assigned at least 50% probability to just 37 of 166,800 scored trades. Six of those trades were profitable. This threshold missed 66,438 of 66,444 profitable cases. The model has little value as a binary profit signal in this test.

| Forecast | Accuracy at 50% | Brier loss | Mean absolute net error |
|---|---:|---:|---:|
| Chart model | 60.88% | 0.24023 | 7.36 pp |
| Original V6 | 60.45% | 0.24643 | 7.62 pp |
| Expanding historical averages | 60.90% | 0.24002 | 7.59 pp |

The mean predicted chance of profit was 43.23% and the observed rate was 39.10%. The accuracy difference versus original V6 had a 95% interval of −2.39 to +2.91 points. The Brier loss reduction had an interval of −0.00419 to +0.01841. Counts pool companies. Accuracy, probability scores and return averages weight each date equally. The code uses the same 884 origin dates, 196,242 mature forecasts, fees and screening rules for both versions. Forecasts for 29,442 mature cases were unscorable.

The revised top tenth returned −0.30% after costs and −0.87% under stress. Its fitted return averaged +0.44%. Of 19,990 selected trades, only 13,169 were scored. The average excess return on 883 paired dates was +0.48 points with a 95% interval from −0.66 to +1.70. Missing exits and thin trading were unusually common in that group. These are hypothetical individual trades. The comparison has yet to establish a profitable strategy.

## Method

Each eligible share receives centered percentile ranks across all eligible peers at the same close. All ranks and market averages are computed before excluding unresolved outcomes. The 16 inputs cover sector momentum, sector-relative return, daily and prior volume, volatility, downside, trading cost, money flow, distance to VWAP, signed volume, volume trend, drawdown, true range ratio, daily return, opening gap and stochastic position. See [chart definitions](../desk/technical.md). The daily volume input uses the current session divided by the inclusive 20-session average. The browser's relative-volume study compares with the previous 20 sessions.

Logistic regression uses C = 0.1 and ridge uses penalty 35. Both use centered ranks in their original units and equal total weight per date. Each estimate is averaged with a zero-drift scenario. Write σ for the 20-return population standard deviation times √20, and c for the simulated cost fraction at a flat price. The probability anchor is the day's peer mean of Φ(−c / (0.90 × max(σ, 0.0001))). The return anchor is −c − 0.10 × σ / √(2π). These are normal-distribution approximations to the cost threshold and tax drag. Scoring uses actual recorded opening prices and the full rounded cost calculation. The displayed contributions equal half the product of a centered peer rank and its ridge weight, holding other ranks and the cost scenario fixed.

We explored feature sets on earlier years, then compared the chart model on previously studied 2023–2026 outcomes. Before adding the zero-drift scenario, the rank model scored 59.73% accuracy and 0.24030 Brier loss. We also tested an annual market model using the index since 1997, lagged returns over 1–240 sessions, volatility, range expansion and drawdown. Replacing the probability anchor with that estimate lowered Brier loss to 0.23917 but lowered accuracy to 58.86%. We kept the simpler scenario. These choices used the reported data. The intervals describe this archive and exclude selection uncertainty.

The new model starts a separate forward comparison. An existing first issue keeps its original forecasts. Run the reproduction command below to regenerate both historical comparisons and the current weights. The current JSON gives original V6 and V5 estimates for their own top groups. The following sections document the first V6 experiment.

## Original V6 design

Use the 17 December 2026 archive from 2017 onward. At each close, require 20 consecutive valid changes. Predict positive net return and mean net return for 100 shares bought at the next open and sold 20 sessions later. Use Desk costs, with slippage of 0.2% per side and a stress check of 0.5%. Missing or broken paths, single-price fill bars and fill volumes below 1,000 shares are unscored. Rank before exclusions. Use a fixed expanding yearly fit starting with 2023 tests, strictly earlier matured outcomes, equal total weight per origin. Standardize on training rows. Use L2 logistic regression (C 0.05) and ridge (penalty 100) with momentum, sector trend, regime, volatility, liquidity and costs.

Compare the highest tenth by fitted net with all eligible, highest momentum and the earlier V5 grouped scenarios repriced for 100 shares. Compare Brier scores with historical prevalence and V5. Average first across shares then dates. Use 40-session circular date blocks for uncertainty. This is an exploratory historical comparison on previously seen archives.

## Findings

Across 884 origin dates from 1 January 2023 through 18 November 2026, the V6 top group lost 1.16% on average after assumed costs. V6's mean estimate for those scored cases was a gain of 1.42%. Its estimated 45.4% chance of profit compared with a 38.1% observed frequency. **This experiment did not demonstrate an advantage.**

| Group | Scored / mature | Mean net | Mean under stress | Positive |
|---|---:|---:|---:|---:|
| Highest V6 tenth | 15,392 / 19,990 | −1.16% | −1.72% | 38.1% |
| All | 166,800 / 196,242 | −0.78% | −1.35% | 39.1% |
| Highest 20-session momentum tenth | 17,482 / 19,990 | −0.54% | −1.11% | 39.8% |
| Highest V5 grouped mean tenth | 14,366 / 19,990 | −1.88% | −2.44% | 37.5% |

V6 minus all shares averaged −0.37 percentage points, with a descriptive 95% block interval of −1.59 to +0.90 points. Intervals against momentum and V5 also span zero. The top V6 group gained in 2024 and lost in 2023, 2025 and 2026. Across all scored cases the V6 probability had a Brier score of 0.24643 versus 0.24002 for the yearly training frequency and 0.24404 for V5. Lower is better. At a 50% threshold V6 classification accuracy was 60.45% versus 60.90% for historical frequency and 59.13% for V5. The pooled calibration bins in the JSON weight cases equally. Among 50,014 cases with estimated probabilities from 40% to below 50%, the mean forecast was 44.0% and 34.8% made a hypothetical gain.

## Interpretation

Outcomes use the raw opening price, rounded costs, a 10% tax assumption on positive gross gains and a levy, commission and flat charge per side from the Desk sandbox. There are no dividends or actual orders. A consistent raw price change within 0.02 percentage points of the published change is a proxy for price continuity. An uninterrupted sequence of 21 future links is required. Fill-day liquidity is assessed retrospectively. The per-day ranking selects the highest tenth rounded up before these checks, with alphabetical tie breaking. Unresolved positions are dropped without substitution. Another 5,547 forecasts had yet to mature. Missing outcomes are especially frequent among the highest ranks. The directory and sectors come from the later vintage, so past listings or sectors may be missing or revised. That bias and hypothetical fills limit any profit interpretation.

V5 uses the eight peer groups in [long.py](long.py) and converts 51 equal-weight raw scenarios into returns using each signal close as the unknown opening price proxy. The JSON fields named prob and estimate within any group describe V6 forecasts for that group. V5 probability accuracy uses its own scenarios. The tests share data and overlapping holding periods. Intervals use 2,000 circular resamples of 40 consecutive forecast dates. They cannot cover errors in the data or model selection across versions. Freeze the estimates before the next opening print and await future results for an independent check.

## Reproduction

From work/lab run `python -B forecast/v6model.py --archive ../dec17.zip` and `python -B -m unittest forecast.test_v6model`. The zip is verified against [the saved vintage](vintage.json) and originated from [Baral's archive](https://codeload.github.com/binayabaral/nepal-market-data/zip/0430bf42ea16e0cfb3b4011a06518963fc80ce5b). The model uses NumPy, pandas, scikit-learn and threadpoolctl. The [JSON](v6model.json) saves weights, archive and market SHA-256 digests and fold cutoffs. Calling `forecast.v6model.predict(tape)` scores the last complete trading day using frozen weights and no network. Each eligible symbol has a probability of positive net return, estimated net return and trailing momentum as fractions. A rank of 100 denotes highest fitted net within that snapshot. This relative rank may still correspond to a loss.

The procedure follows [rolling origin evaluation](https://otexts.com/fpp3/tscv.html) with weights fixed for a year. See [Gneiting and Raftery (2007)](https://doi.org/10.1198/016214506000001437) for proper probability scoring.
