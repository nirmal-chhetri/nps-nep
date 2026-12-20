# NEPSE close-to-close probability experiment

**The primary procedure did not establish extra forecasting skill.** In its 40-date calibration period, a simple historical frequency estimate beat every tested blend. That procedure consequently gives the same probability vector to every eligible share within a refit block. The separately displayed company-specific estimate did better in the subsequent historical comparison. Its inclusion in the display was a later decision and needs confirmation on genuinely new dates.

## Results for the 16 December 2026 snapshot

The test spans 100 target sessions from 9 July through 16 December 2026. Each prediction used the preceding close as its origin. There were 26,518 forecasts and 26,465 comparable outcomes covering 279 symbols. These comprised 14,425 declines, 953 unchanged closes and 11,087 rises. Eleven next records were absent and 42 had a possible adjustment or other discontinuity. They retained forecasts but received no score. The final origin, 16 December, supplies 259 estimates without observed outcomes. Their event time is the next index session. No assumption is made about its calendar date.

| Historical method | Three-class Brier ↓ | Move Brier ↓ | Exact class accuracy ↑ | Log loss ↓ |
|---|---:|---:|---:|---:|
| Expanding frequency | 0.526607 | 0.245979 | 54.48% | 0.816694 |
| Market and sector logistic | 0.521786 | 0.243467 | 54.94% | 0.811806 |
| Company logistic | 0.513211 | 0.238886 | 56.39% | 0.801448 |
| Histogram gradient boosting | 0.517259 | 0.241116 | 56.43% | 0.806011 |
| Primary calibrated blend | 0.526607 | 0.245979 | 54.48% | 0.816694 |
| Experimental equal-weight average | 0.510389 | 0.237463 | 57.11% | 0.797716 |

Accuracy counts whether the most probable of **three** outcomes occurred. A historical accuracy of 57.11% does not imply a particular share has a 57.11% chance of rising. Brier loss assesses the entire distribution and penalizes confidently wrong forecasts. Move Brier is computed separately on the 25,512 actual rises or declines. All four scores average company observations within each date and then weight dates equally.

The experimental average had 0.01140 lower three-class Brier loss than the market and sector control, with a paired 95% interval from 0.00303 to 0.01910. Its corresponding move-loss improvement was 0.00600, with an interval from 0.00161 to 0.01010. These exploratory differences require independent confirmation on future dates. During the preceding calibration period the same average had **higher** loss than frequency, 0.54815 versus 0.52207. The primary procedure preserved that earlier decision. The experimental output has no new tuning.

* **Calibration.** Across pooled share observations the experimental estimates assigned 40.13% mean probability to rises. The observed rise frequency was 41.89%. Among the 634 observations forecast at 60–70% for a rise, the mean estimate was 63.94% and the observed frequency was 58.99%. The probability bins contain dependent observations. No claim is made that each bin is reliable.
* **Market conditions.** The experimental Brier loss was 0.51399 on 24 dates when the trailing index return was below −3%, 0.51171 on 73 middle dates, and 0.44944 on just three dates above +3%. The last group is too small for a stable conclusion.
* **Limitations.** A later directory of listed shares and sector classifications can introduce survivorship and classification bias. Historical publication times and revisions are unknown. Bar dates are proxies for availability after the close. An apparently continuous series does not prove the absence of a corporate action. The model conditions on an observable fresh next close. It estimates neither the chance of a trade nor the size of any change, fees or net return. There is no independently verified live feed in this experiment.

## Reproduce

Use Python with the parent kit's pinned dependencies. Run from the kit root. No downloads or live market connection are needed when the snapshot and dependencies are present.

```sh
python forecast/train.py
python forecast/test_train.py -v
python forecast/train.py --input desk/market.json --output forecast/repeated.json
```

The trainer reads the local chart snapshot and writes compact JSON atomically. The default paths work from other directories as well when the script is located by its full path. The tests target the default output and matching input. A newer input naturally changes dates and estimates. A full historical rerun on a new snapshot can also revise older predictions because the window and data vintage change. Preserve each dated output for any prospective comparison.

The tests reconstruct eligibility, outcomes and the simple baseline using scalar Python arithmetic, independently rescore both rounded forecast streams, validate date boundaries and probability sums, and remove later observations before refitting the first holdout day. The full forward comparison is chronological. Earlier test labels become training observations only after the relevant market close. The future-deletion test checks the implemented feature and fitting cutoff. It cannot address source revisions before the archive was collected.

## Reading the output

| JSON field | Meaning |
|---|---|
| `asof` | Most recent dated close in the supplied chart snapshot |
| `predictions[origin][symbol]` | Primary blend in down, unchanged, up order |
| `experimental[origin][symbol]` | Equal average of the two company-specific models, separately identified as exploratory |
| `report.models` | Full-precision historical scores on comparable outcomes only |
| `report.comparisons` and `report.experimentalComparisons` | Control loss minus candidate loss, paired by date. Positive favors the candidate. The main interval uses 10-date blocks, with lengths 5 and 20 shown as sensitivity checks |
| `report.calibration` and `report.experimentalCalibration` | Per-class pooled means, observed rates and count-weighted absolute calibration gaps in fixed 10-percentage-point bins |
| `report.folds`, `report.blend_fit`, `report.latest_fit` | Forecast origins, training cutoffs, counts and the earlier calibration decision |
| `report.input_sha256` and `report.source_revision` | Exact snapshot digest and source revision. Compare these before joining a later chart snapshot |

Each stream has 100 historical origin dates plus the latest one. Missing symbols lack the required 21 consecutive price bars. A missing symbol conveys no directional opinion. Each exported triple sums to one using six decimal places. The experiment uses only daily observations, without intraday updates, later issuer reports or quote metadata.

See [the original protocol](protocol.md) for the timing, features, model settings, statistical criteria and methodological sources. See [the separate display decision](extension.md) for why the two forecast streams are retained. Input prices come from the parent chart snapshot based on [Binaya Baral's pinned archive](https://github.com/binayabaral/nepal-market-data/tree/1a11e5ee2f43eff4508de1fdc439b75a07dd32aa).

## One later quote snapshot

The 16 December output was already saved before the 17 December regular session. Around 15:08 NPT on 17 December 2026, the [delayed YONEPSE file](https://raw.githubusercontent.com/Shubhamnpk/yonepse/main/data/nepse_data.json) contained dated last trades for all 259 forecast shares. MAKAR had a changed reference price and was excluded. The experimental blend matched 170 of 258 price directions (65.89%, Brier 0.48856). Historical frequencies matched 161 (62.40%, Brier 0.50754). These are provisional last-trade comparisons, which may differ from finalized close data. The collection time is a local observation. Neither the source nor the forecasts have an independent timestamp attestation.

This secondary check was exploratory. Companies moving together in a single session are dependent. It adds just one date with a different price source. Do not pool these numbers with the rolling report, which may later include this date. The saved prices, estimates, input references and exclusions are in first_check.json. Run `python forecast/verify_check.py` to recompute the numbers without network access.
