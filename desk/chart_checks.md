# Independent historical price and indicator checks

The 16 December 2026 archive gives internally consistent prices and indicators for the two examples below. Its sources are third-party historical data. Agreement between them cannot establish exchange authorization, latency or current executable prices.

## What was checked

The archive came from [Binaya Baral's pinned commit](https://github.com/binayabaral/nepal-market-data/tree/1a11e5ee2f43eff4508de1fdc439b75a07dd32aa). The second price record came from the archived [YONEPSE data file](https://github.com/Shubhamnpk/yonepse/blob/main/data/nepse_data.json). The latter link is mutable. The three original input hashes, chart snapshot hash and tested JavaScript hash are in `verified.json`. The check confirms that the local originals match the embedded hashes. It does not authenticate earlier versions or independent upstream feeds.

* All 6,753 positive index dates and levels matched. All 94,573 stored price bars for 285 listed ordinary-share symbols matched their source dates, open, high, low, close, quantity and published percent change. The traded amount tolerance was half a paisa. This comparison covers retained observations only.
* For 278 symbols with a 16 December 2026 close, the second record agreed on date, last price, high, low, volume, turnover and reported percentage change. Last price is a separate field from closing price. These records agreed here. The timestamp timezone of the secondary records is unverified.
* A separate Python calculation using 32-digit decimal arithmetic matched the JavaScript eligibility result for all 285 symbols. Thirty-seven satisfied the historical filter. Seven older records were excluded. The remaining 241 failed another check.
* Synthetic missing history, an older close, an internal gap and a contradictory daily percentage change all prevented a pass. The latter two reset rolling statistics.
* In the amended timestamp validator the two previously accepted stale cases, five hours old and from an earlier year, now fail. A valid instant with an explicit offset passes at 90 seconds old or 5 seconds ahead of the test clock. One millisecond beyond either boundary fails. A missing offset, duplicate timestamp and negative price also fail. These tests check input validation. They cannot establish freshness after display or prove the origin of a submitted timestamp.

## Numerical examples

| Field on 16 December 2026 | [ADBL](https://github.com/binayabaral/nepal-market-data/blob/1a11e5ee2f43eff4508de1fdc439b75a07dd32aa/data/nepse/ADBL.csv) | [NABIL](https://github.com/binayabaral/nepal-market-data/blob/1a11e5ee2f43eff4508de1fdc439b75a07dd32aa/data/nepse/NABIL.csv) |
|---|---:|---:|
| Open / high / low / close in NPR | 355 / 361 / 355 / 359 | 555 / 555 / 549 / 552 |
| Shares traded | 198,124 | 26,851 |
| Continuous valid observations | 147 | 46 |
| 20-session simple moving average | 352.545 | 553.190 |
| 50-session simple moving average | 336.088 | Insufficient history |
| 200-session simple moving average | Insufficient history | Insufficient history |
| RSI, 14 periods | 61.779135 | 53.347851 |
| Average true range, 14 periods | 8.297715 | 10.433039 |
| MACD, 12 and 26 periods | 7.343402 | 1.713607 |
| Signal, 9 periods | 8.034503 | 2.779970 |
| 20-session upper / lower bands | 373.443371 / 331.646629 | 559.306175 / 547.073825 |
| 20-session price change | +7.517221% | +0.363636% |

The 29 April ADBL record had an open of 311.8 above its high of 311.0. Its uninterrupted history therefore starts on 30 April. On 30 September NABIL closed at 530.7 after 566, while the recorded change was −1.55%. That exceeds the 0.02 percentage-point continuity tolerance. The chart correctly restarts there. This test does not establish the reason for that discrepancy.

The arithmetic cross-check also included the trailing average turnover, current volume relative to the preceding 20 volumes, performance relative to the index and previous 20-session low and high. It used simple-average initialization for exponential lines, Wilder smoothing for RSI and average true range, and population standard deviation for the bands. The implementation comparison used absolute tolerance 10⁻¹⁰ or relative tolerance 10⁻¹¹.

## Additional strict historical comparison

After the original results were available, an independent check found that the chart requires the open to fall within the high-low range. The original close-based Baral test could retain a usable close with a faulty open. Adding the chart's opening-price check excluded 121 of 59,491 raw observations over the 2026 input period. Five of 15 decision dates changed eligibility. The original study remains separate.

Across all 285 names and all 15 decision dates, the stricter Python replication matched JavaScript's eligible set, every passing name and the first five under the stated historical ranking. Independent chart-based calculations also matched entry counts, resolved counts and gross returns in both arms on each date. This comparison tests the fixed screen and historical hypothetical holdings. It does not evaluate personalized allocations, additional filters or sell decisions.

| Strict comparison from 22 April to 14 December 2026 | Screen | Eligible equal weight |
|---|---:|---:|
| Entries / resolved | 67 / 66 | 3,133 / 3,007 |
| Cumulative, zero costs | −18.68% | −14.87% |
| Cumulative, 1% assumed round trip | −29.08% | −26.89% |
| Cumulative, 1% cost with −10% per unresolved position | −30.50% | −30.95% |
| Peak-to-trough at period boundaries with 1% costs | −30.32% | −26.89% |

The primary scenario assumes zero gross return for each unresolved position and charges costs on every entry. At 1%, the screen's average ten-session result trailed the eligible comparison by 0.161 percentage point. The exploratory 95% paired interval covered −1.813 to +1.515 percentage points. The sign of the cumulative difference changes under the missing-position stress. This short retrospective comparison does not establish a reliable advantage.

## Reproduce offline

Place `strict.py` beside `experiment.py` and `baral_loader.py`. The parent kit dependencies and matching market ZIP are required. The optional chart check additionally needs Node 18+ and the matching chart directory. The separate decimal audit uses Python's standard library and Node. Supply the archived `market.zip`, `stocksnow` and `fundnow` originals in the cache directory. Updated public files may have different hashes.

```sh
python strict.py /path/to/market.zip --verify-desk /path/to/desk --output repeated-strict.json
python check_charts.py --desk /path/to/desk --cache /path/to/cache --study /path/to/results.json
```

The optional `--study` comparison refers to the original `results.json`. Its five reported chart differences document the reason for the separate stricter check.
