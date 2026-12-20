# NEPSE historical screen comparison

**The rule did not show a consistent advantage after costs.** At the assumed 1% round-trip cost, the screen lost 14.20% in the longest window, gained 9.22% in the nine-cycle check and lost 32.22% in the most recent window. Cash earned an assumed zero in each period. The histories differ in length, membership and data quality. Keep their returns separate.

## What the test measures

After each decision close, the screen required the close and 20-session moving average to exceed the 50-session moving average, positive 20-session momentum, 50 consecutive valid closes with 49 unbroken price links and average 20-session turnover of at least NPR 1 million. It allocated 20% per name to at most five qualifying shares with the highest 20-session returns. Unused slots remained in cash. The comparison weighted all names passing the history and liquidity requirements equally.

Each historical simulation entered at the next available market-date close and held through ten subsequent archive dates. An absent or unusable entry kept that slot in cash. There was no substitution. Costs apply to the entered weight, including repeated positions. The 1% illustration charges one rupee per hundred rupees initially invested across the round trip. Closing prices cannot show whether an investor could have traded at that price.

| Archive and simulated first entry to last exit | Holds | Screen | Eligible comparison | Mean exposure | Worst cycle | Peak-to-trough decline |
|---|---:|---:|---:|---:|---:|---:|
| Regmi, 2 Jan 2019 – 22 Jun 2022 | 78 | −14.20% | +10.57% | 78.21% | −22.05% | −45.24% |
| Sapkota, 16 Nov 2025 – 9 Apr 2026 | 9 | +9.22% | +1.94% | 100% | −7.38% | −7.38% |
| Baral, 22 Apr – 14 Dec 2026 | 15 | −32.22% | −28.28% | 94.67% | −12.14% | −33.40% |

Returns compound over the available complete cycles only. Exposure and risk columns describe the screen. Drawdown is measured at cycle boundaries and can understate losses inside a cycle. Ten archive dates spanned 13–68 calendar days in the first sample, including a 2020 interval from 5 March to 12 May.

For the Regmi window, the screen trailed the eligible comparison by 0.271 percentage point per cycle on average. The exploratory 95% interval ran from −1.409 to +0.897 percentage points. Baral's corresponding difference was −0.322 points, with an interval of −1.977 to +1.466 points. The latter relies on only fifteen cycles. Sapkota's +0.889 points comes from nine cycles, below our twelve-cycle minimum for an interval. These are paired differences of arithmetic means, distinct from the compounded returns in the table.

## The assumptions matter

| Assumed total cost per round trip | Regmi screen | Sapkota screen | Baral screen |
|---|---:|---:|---:|
| 0% | +57.92% | +19.37% | −21.63% |
| 0.5% | +16.49% | +14.20% | −27.10% |
| 1% | −14.20% | +9.22% | −32.22% |
| 1.5% | −36.89% | +4.44% | −37.00% |

**Missing outcomes are a major limitation.** In Regmi, 34 of 305 entered screen positions and 712 of 5,435 comparison positions lacked a verified ten-date path. The screen had 2 unresolved positions among 45 in Sapkota and 1 among 71 in Baral. The table assumes each unresolved holding earned zero before costs, with the money immediately available again at the end of that cycle. That assumption may be materially wrong. At the 1% cost, assuming each unresolved position lost 10% before costs changes Regmi to −56.65% for the screen and −52.73% for the comparison. The corresponding screen outcomes become +4.77% in Sapkota and −33.58% in Baral.

Skipping entries after a daily jump of at least 9.9% changes the main screen result to −19.29%. Real restrictions on trading, commissions, settlement, spreads, taxes, corporate actions, lot sizes and unavailable exits can affect results in other ways. Market turnover does not guarantee an executable order. The backtest assumes fractional allocations and immediate reuse of proceeds, without a household budget or withdrawal model.

All windows are retrospective. Later symbol lists can introduce survivorship bias. Unobserved market dates, stale classifications and backfilled data can also bias results. The screen was chosen after other studies had examined these sources. Its gains in one short window give little evidence about future performance.

## Reproduce

Keep this directory alongside the parent kit's `study.py` and `sources.json`. Install the parent `requirements.txt`. The unit checks and saved result reconciliation run without downloading data.

```sh
python test_experiment.py -v
python experiment.py /path/to/source-zips --output repeated.json
```

Use [Dinkar Regmi v7](https://www.kaggle.com/datasets/dinkarregmi/nepse-dataset), [Bibek Sapkota v1](https://www.kaggle.com/datasets/bibeksapkota22/nepse-dataset) and [Binaya Baral's pinned snapshot](https://codeload.github.com/binayabaral/nepal-market-data/zip/1a11e5ee2f43eff4508de1fdc439b75a07dd32aa). Name the files `dinkarregmi.zip`, `bibeksapkota22.zip` and `market.zip`. Use `--market /path/to/market.zip` for an alternate Baral location. All three originals must match the embedded SHA-256 digests. Later snapshots or differently packaged ZIP files will fail this check. Source archives are separate from the code. No network access is needed once the files and dependencies are available.

* [Original protocol](protocol.md) defines the rule, samples, missingness, outcomes and resampling.
* [Calendar amendment](amendment.md) explains the 75 empty Sapkota dates detected after an initial all-cash result.
* [Baral extension](baral.md) defines the later calendar, membership and 0.02 percentage-point continuity check. The source lacks explicit reference prices. The earlier price-limit quality screen was omitted for this check.
* [Results](results.json) contains protocol hashes, provenance, per-window counts and aggregate period records. Each sample has `screen`, `eligible` and `cash` arms. Under each arm, `by_cost` uses percentage keys while stored returns are decimal fractions. Mean exposure is the average share of capital entered per cycle. `missing` counts first failure reasons. `comparison` gives paired differences, and `sensitivity` gives alternative missingness and execution scenarios at the 1% cost. The records contain no orders or individual selections.
