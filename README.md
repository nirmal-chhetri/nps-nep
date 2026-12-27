# NEPSE Desk V6

> **Project closed · 27 December 2026.** The final five-year portfolio lost **2.00%** after modeled costs while the NEPSE price index gained **8.18%**. Only the drawdown criterion passed. We ended development of the stock picker. The app and its adviser remain available for historical research and simulation only.
>
> [Research findings and archive guide](RESEARCH.md) · [Final backtest](forecast/research/final/README.md) · [Trade ledger](forecast/research/final/main_trades.csv) · [Daily balances](forecast/research/final/daily.csv)

## Archived application guide

The instructions below describe the saved software. The closing test evaluated a quarterly investment strategy. It did not validate the app's individual recommendations.

In **Analysis**, select any share and choose **Set my limits**. Enter the amount available for that company, the loss you could absorb and your longest holding period. The [personal adviser](desk/adviser.md) gives a practice decision and duration. Use **Why?** for the checks or **Test saved close** for a historical result when prices are stale.

In **Planner → V6 → Compare companies**, choose **Sector model net** or **Rise chance** to inspect the [sector and volatility study](forecast/sector.md). The rise screen can restrict the list to the market’s highest fifth before filtering by sector. The estimated 20-session net return uses a next-open entry. A next-close rise can occur before entry. These experimental views leave the budget checks unchanged.

In **Analysis**, choose **Next close** for the 65-input direction forecast or **20 days** for a 100-share after-cost estimate and its three largest peer-rank effects. **Expert view** shows the rolling 20-day channel, money flow, relative volume and return versus NEPSE. Inspect each session with the pointer or arrow keys. The [direction study](forecast/README.md) covers 700 earlier dates and a recent 100-date test. The [20-session study](forecast/v6model.md) shows smaller return errors and very few positive calls at the 50% threshold.

Run `python build.py` after installing requirements.txt and Node 18+. Open public/index.html and choose **Planner → V6**. Test 100-share trades over 20 sessions. Inspect dated notices, sector comparisons and historical results. Read [the project roadmap](ROADMAP.md) for the practical limits and [the V6 study](forecast/v6model.md) for evidence. No real orders are placed.

For the previous planner choose **V5 · Other periods**. Set a budget, reserve, horizon and risk allowance, then choose **Simulate plan**. Select any symbol for the reasons and scenario range. The planner is a fixed historical research snapshot, separate from the updated daily charts. Read [the V5 guide](forecast/V5.md) before interpreting results.

## Analysis and Sandbox

## A short guide

Unzip the kit and open **public/index.html** in a current browser. Analysis and Sandbox work offline with the included snapshot. All trading is simulated. The app never asks for broker or payment details.

1. Select a company or press **/**. Use the search box, sector filter or ranking by forecast. A share can rank first even when all estimates are negative. A dash means the history did not qualify for an estimate.
2. **Analysis** opens on the five-session outlook. It asks whether buying 10 shares at the next open and selling five index sessions later could leave money after costs. Try three or ten sessions. **Next close** asks a different question about the next day's closing direction, regardless of trading costs. A predicted rise can still lead to a loss.
3. Choose **Expert view** for candlesticks, overlays, technical indicators, comparisons with NEPSE and forecast history. Inspect a day with the pointer or keyboard. The cards use the last daily bar. See [definitions](desk/technical.md). Open **How well did the model work?** for experiment results, cost assumptions and the dated forecast archive.
4. In **Sandbox**, use **Reset account** to set your pretend NPR budget and first date. Manually queue a practice purchase, then press **Next day**. **Size by budget** calculates a quantity once using the reference price. The next price can move. The account's available cash is the hard spending limit. The break-even price is an estimate of the raw sale price required after assumed expenses.
5. To test a rule, choose **Market replay**, select a rule, enable **Let the model trade** and press **Run to end**. Use **Play** for a slower replay. Auto trading applies to the selected company and may sell existing practice holdings. When switching company or rule, enable it again. The after-cost rules and top-tenth exercise use 10 shares regardless of manual ticket size. The direction rule uses the selected quantity. Check **Orders**, **Trades** and **Save trades**. Use a fresh account when comparing rules.
6. A **Wait** verdict can leave cash untouched throughout the replay. To observe a rule that trades in this snapshot, try **Next close · Direction** on GUFL or **Top 10% · 5 days** on CIT. These are historical demonstrations chosen for visible activity. Both lost virtual money in the 17 December experiment. Top 10% can buy when the estimate is negative.
7. **Follow quotes** uses a separate practice balance and the direction rule. It needs a valid quote timestamp strictly after order submission. Quotes can be hours or days apart. This mode has no simulated settlement delays or volume checks. An open, connected page is needed to observe updates. Automatic orders stop on navigation, and after loading a new page you must enable the rule again. Local storage is per browser. Export before clearing it. Existing saved accounts retain the earlier execution rules until reset.

## What changed on 17 December 2026

Estimates for 259 of 285 companies qualified at the last close. We trained three new models on historical examples with two simulated openings, including charges. The directional experiment scored 57.40% against a past-frequency baseline of 54.28% over 26,456 comparable outcomes on 100 dates. This model was chosen for display after looking at earlier results. The original calibration procedure selected historical frequencies. The next-close results and the after-cost results have different targets. Earlier papers and results in the kit are dated studies.

| Holding period after entry | Comparable cases | Profitable | Mean return after costs | Probability loss | Baseline loss |
|---|---:|---:|---:|---:|---:|
| 3 trading days | 21,992 | 17.32% | −2.60% | 0.14218 | 0.14449 |
| 5 trading days | 21,429 | 19.95% | −2.77% | 0.15837 | 0.16166 |
| 10 trading days | 20,074 | 22.80% | −3.36% | 0.17327 | 0.17861 |

Each example assumes 10 shares and both fills. Each date has the same weight. Examples overlap and are dependent. About 15–16% of mature cases failed the price or liquidity screens. Lower Brier loss means more accurate probability estimates on average. The five-day probability loss improved by 0.00329 versus the historical baseline, with an exploratory 95% interval of 0.00115 to 0.00569. The ten-day interval included zero. All three models overestimated how often outcomes were profitable. These results are conditional on historical prices and do not establish future performance.

### What happened to pretend money?

Each of 279 independent company accounts started at NPR 100,000. We used 0.2% adverse slippage per side, tiered commission, a transaction charge, a per-transfer fee and 10% assumed tax on positive gross gains. The tax is a fixed scenario across dates that span a rate change. Market replay now uses a two-session settlement proxy. A volume cap of 1% per company per account and a rule excluding single-price sessions are retrospective approximations. Actual opening liquidity is unknown.

| Rule | Accounts that traded | Closed trades | Mean final gain or loss per account |
|---|---:|---:|---:|
| Main five-day rule | 0 | 0 | NPR 0.00 |
| Direction with a five-session holding period | 268 | 735 | −NPR 229.75 |
| Direction with a 55% reversal signal | 268 | 822 | −NPR 198.02 |
| Exploratory highest-ranked tenth | 137 | 635 | −NPR 491.24 |
| Buy once and hold | 241 | 0 | −NPR 554.36 |

The main test requires at least 55% estimated profit probability and positive expected net return. It made zero trades, as did the three- and ten-session variants. This does not demonstrate profitable execution. We added the ranking exercise after seeing the absence of qualifying trades. Mean outcomes include inactive accounts and open holdings marked before any future sale costs. Differences in exposure and unresolved holdings limit comparisons. These are separate accounts, not a combined portfolio. Only the direction, after-cost and ranking rules are interactive. Other comparisons appear in the results panel.

### Independent future checks

The first record for 17 December was saved at 20:02 Kathmandu time. No outcomes were available when it was issued. The archive stores only the last forecast of a daily snapshot, preserves revisions separately and checks linked hashes. A later rerun can change historical predictions. Only timely original records count in the prospective table. The archive relies on the local clock, file integrity and a conservative deadline. A forecast embedded in a locally rebuilt kit has no independent timestamp certification. Outcome checks use later available daily bars, which can themselves be revised. Missing dates are excluded or pending, never silently moved to another day. The server checks for new snapshots while the app is in use. It cannot retroactively issue forecasts for missed days.

For details, see [net model and uncertainty](forecast/net.md), [trading experiment](desk/policy.md), [settlement](desk/settlement.md), [fees and sources](desk/evidence.md), [forecast archive](forecast/ledger.md) and [direction study](forecast/README.md). The 17 December tables above describe the original dated run. After a refresh, use the app's dynamic tables and current JSON files.

## Prices and updates

- [Binaya Baral’s daily archive](https://github.com/binayabaral/nepal-market-data) supplies raw daily prices and the index. [YONEPSE](https://github.com/Shubhamnpk/yonepse) supplies delayed observations. Time fields without an offset are assumed to be Nepal time. Both are community sources. The provider checks found no verified public real-time exchange stream. See [the feed audit](desk/feed.md), [follow-up](desk/recheck.md) and both [license](desk/licenses/Baral.txt) [notices](desk/licenses/Yonepse.txt). Confirm upstream exchange rights before redistribution.
- The served page checks for new quotes every five minutes while visible. The source may publish only hourly or less often. A last trade timestamp measures the age of an observation, which can exceed any feed delay. The daily model and candles never consume intraday prices. The service checks the daily archive revision every 30 minutes while in use. It keeps the last verified snapshot if coverage, price agreement, training or the build fails. New dates change the rolling evaluation window. Preserve each dated kit for prospective comparisons. The static study notes above refer to the original dated run.
- Offline use needs no account. Under **Sources & timing**, the manual update can retrieve delayed quotes when connected. An optional authorized HTTPS relay can stream server-sent events with CORS enabled. Each message must contain JSON like `{"symbol":"ADBL","price":359,"asof":"2026-12-16T14:59:59+05:45"}`. Replace that historical time with the real observation time. An event must be at most 90 seconds old, newer than the current mark and never in the future. A valid timestamp cannot authenticate a publisher. Use a URL without credentials, tokens, query strings or account details. The browser connects directly to a relay you choose.

## Rebuild and verify

Use Python 3.12 with time zone data and the supplied requirements. Run from the extracted project directory. Install Node 18 or later for rebuilding, batch comparisons, daily server refresh and JavaScript tests. The included snapshot and prebuilt dashboard work offline without these tools.

```sh
python -m pip install -r requirements.txt
python forecast/train.py
python forecast/net.py
python build.py
python serve.py
```

The server listens by default at http://127.0.0.1:3000/. Run `python build.py --issue` to record an original currently available forecast or later revision. The daily server uses this option for new verified snapshots. Rebuilding without it reads the existing archive. The builder rejects a mismatch between the forecast input hash and the supplied tape. The trainer and packager replace completed outputs atomically. To rerun the research and tests from the snapshot, use the following commands.

```sh
python -m unittest -q
python empirical/test_experiment.py -q
python forecast/test_train.py -q
python forecast/test_net.py -q
python forecast/test_score.py -q
python forecast/test_ledger.py -q
python forecast/score.py
node desk/test_engine.js
node desk/test_technical.js
node desk/test_paper.js
node desk/test_strategy.js
node desk/test_settlement.js
node desk/test_policy.js
node desk/policy.js > paper-results.json
```

The tests intentionally simulate failed updates and check rollback. The full independent archive comparison also requires the pinned external archive. See [technical verification](desk/technical.md). The separate [earlier momentum study](empirical/README.md) and **public/research.html** retain prior research. Their models and periods differ from the dashboard experiment.

## Original Research Lab

## What the study found

Company history did not consistently add predictive skill. The primary later-period experiment used 63,329 scored observations on 356 dates from January 2021 to June 2022. The market and sector comparator had lower three-way and nonflat Brier losses. The three-way difference remains inconclusive. A separate transfer check used 19,945 scored observations on 123 dates from September 2025 to April 2026. Simple historical frequencies had the lowest losses there. Full results, bootstrap uncertainty, calibration bins, data exclusions and coverage appear in public/study.json. See protocol.md for assumptions and design.

This pilot measures historical data, with rates conditional on having comparable closes. Static directories may omit formerly traded firms. Archive dates may omit sessions. Timestamps and references cannot be fully reconciled. Historical scoring does not establish live reliability or individual suitability.

## Reproduction

The analysis used Python 3.12 on Linux. Use a dedicated environment and install the dependencies in requirements.txt. The published audit of two index papers uses only the Python standard library.

1. Run `python -m unittest -v` for checks on example data and the supplied summary.
2. Run `python audit_nepse.py --table-only` to check the Dahal et al. counts offline. Run `python audit_nepse.py` to verify commit-pinned Malla et al. files over HTTPS. See `--help` for the offline option. The two paper snapshots are optional. The replication log also shows the original paper hashes.
3. The archive study needs the four original, permission-cleared ZIP files identified in sources.json. Place them in a data directory using the exact filenames there. The archives are excluded because upstream redistribution rights remain unresolved. Uploaded versions and SHA-256 hashes are fixed. Source updates, changed packaging or byte mismatches stop the run. The uploader's label does not settle upstream rights.
4. Run `python archive_audit.py data` and `python study.py data` to regenerate the summaries. The first script reads all four archives. The second uses Regmi and Sapkota. The editor-reviewed research catalog in public/studies.json and two event references in examples.json are fixed inputs. The bonus prices are checked against the archive and the formula. The event article hashes are recorded for reference. Those articles were inspected separately.
5. Run the tests again, then `python build.py` to assemble the offline report and ZIP. The build packages only explicitly named files. It excludes the original archive ZIPs.

## Interpretation

The loss reduction equals comparator loss minus the company model loss. Positive values favor adding company information. In Results, choose market plus sector or historical frequencies as the comparison model for the 95% interval. All aggregate accuracy and Brier metrics give equal weight to dates with at least one scorable observation. Calibration groups are pooled by row, with the lower boundary inclusive. The 2025–26 check freezes training in 2022. It combines a time change with a data-source change, so it cannot identify the cause of a performance difference. The archive audit counts all recorded instruments. Counts from different archives overlap.

## Which companies rose?

The exploratory average within-date AUC for the company model is 54.67% in the main test versus 54.17% for the market and sector model. The 95% interval for the paired difference spans −1.09 to +2.07 percentage points. The later check gives 53.63% versus 50.33%. Ordering a rising share above a falling share on the same date can be easier than forecasting the direction of the entire market. The difference in these objectives matters. AUC does not measure percentage of trades won or profits.

## Replay

Use Replay to inspect the original 64,455 eligible historical cases over 357 pairs of archive dates. It opens on the first forecast origin in 2021. The preceding December 31 origin supplies the first January outcome. One eligible date had no valid outcomes. Only 356 dates enter the three-way scores and 349 had both rising and falling shares. Of 209 eligible symbols, NADEP had no comparable outcome. In the final June 28 to June 30 pair, 186 of 189 cases had a reference change. Missing archive dates are one possible cause. There is no interpolation.

The budget is blank by default. Set a hypothetical amount, a per-company percentage ceiling, an allowance and a volatility ceiling. Each ten-share example is tested separately. The method rounds the total value of ten shares up to a multiple of NPR 500, then adds the allowance and rounds up to the next rupee. This can exclude some examples close to the budget cutoff. The assumptions are illustrative. They do not represent an official lot size, fee schedule, achievable execution price or recommended allocation. All filtering runs in the browser. Reveal next moves to see what actually happened. Filtering after examining outcomes can give misleading results.

public/replay.json contains one array per origin with the origin date, next archive date and list of cases. Each case holds a zero-based index into study.json coverage, down and up probabilities in basis points, highest-probability class, outcome, ten-share cost bucket in NPR 500 units and trailing daily volatility in basis points. Flat probability is the remainder. Classes 0, 1 and 2 signify down, unchanged and up. Additional outcome codes 3, 4 and 5 signify missing, invalid and reference change.

## Before considering a live deployment

Verify permission to use a timestamped exchange feed. Reconstruct historical security identifiers, daily calendars, listings, suspensions, mergers and corporate actions as known on each date. Lock the forecasting horizon, baselines, costs and metrics before collecting fresh observations. Test a decision made after the close at a later executable price with trading limits, spread, liquidity, settlement, taxes and all applicable costs. Evaluate net returns, turnover, drawdown, sector exposure and the ability to hold cash. Require consistent results in a prospective paper trial before considering use with real funds. Individual goals, time horizon, cash needs, holdings, loss tolerance and liquidity requirements remain separate inputs for a decision process.

Scope is historical. The original study uses historical records and produces no purchase recommendations. Source names, links and study limitations are included in the dashboard.

## Simulate from today

Choose a company, enter practice cash in NPR and select 1–250 future NEPSE sessions. Run the simulation to see the price range and hypothetical exit proceeds. Drag the slider to inspect a date by session number. Track this forecast saves its original prices in the current browser for comparison with later daily closes. Reopen the app and load daily updates to see progress. Export CSV keeps a portable copy. The separate next-close direction model and neutral price paths answer different questions. See desk/future.md for assumptions. Run node desk/test_future.js to verify the simulation.
