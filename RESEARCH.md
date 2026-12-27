# NEPSE Desk research record

**Closed 27 December 2026.** We ended the stock-prediction project because the final strategy failed seven of eight preselected checks. Some chart signals ranked stocks and improved estimates of volatility. We could not turn those findings into a dependable advantage for a buyer paying the costs of a trade.

## The final decision

The [protocol](forecast/research/final_protocol.md) fixed the selection rules, entry timing, costs and stopping conditions before the portfolio calculation. The strategy used quarterly reports to compare valuation, profitability and year-over-year changes in profitability. It held up to ten companies, limited exposure by sector and halved the number of slots when NEPSE was below its 200-session average.

Starting with NPR 1,000,000 on 16 December 2021, the account made 71 purchases and closed all 71 by 17 December 2026. Twenty-eight made money after costs. The account earned NPR 67,866.70 on the recorded fills before expenses. Brokerage, slippage, tax, transfer charges, levies and account fees consumed NPR 87,830.77.

| Five-year comparison | Ending NPR | Cumulative return |
|---|---:|---:|
| Quarterly strategy after modeled costs | 980,035.93 | −2.00% |
| Same policy under higher execution costs and tax | 943,927.38 | −5.61% |
| NEPSE price index | 1,081,834.78 | +8.18% |
| Hypothetical index position with retail costs | 1,066,770.76 | +6.68% |

The only passing check was a smaller peak-to-trough decline, 19.12% versus 38.42%. The portfolio held only 39.14% of its wealth in shares on average. It spent the first three reviews in cash because too few firms qualified. Starting the comparison on the eve of the first purchase widened the shortfall to 31.75 percentage points. The portfolio beat the index in two of five anniversary years and missed much of the 2024 rise.

[Final report and assumptions](forecast/research/final/README.md) · [Eight checks and all scenarios](forecast/research/final/results.json) · [Quarterly decisions](forecast/research/final/decisions.csv) · [Company ranks](forecast/research/final/ranking.csv) · [Trade ledger](forecast/research/final/main_trades.csv) · [Daily account](forecast/research/final/daily.csv)

## What the earlier work established

Each study had its own dates, eligibility rules and unit of analysis. A hit rate counts correct labels. A hypothetical return describes a particular trade. The closing experiment tracked a single account with limited cash. Only that last experiment produced the portfolio returns above.

| Research question | Finding | Evidence |
|---|---|---|
| Did individual price histories beat simpler forecasts? | In the original 356-date test the market and sector comparator had lower probability error. In the later transfer sample simple historical frequencies led. | [Original design](protocol.md) · [Results](public/study.json) |
| Did a liquid momentum screen work across archives? | With 1% round-trip costs the three periods returned −14.20%, +9.22% and −32.22%. The one positive window contained nine cycles. | [Screen comparison](empirical/README.md) · [Data audit](empirical/baral.md) |
| How strong were the published claims? | The review covered 13 Nepal studies and six international studies. On the later 255 index dates, the chart-based XGBoost forecast got 132 directions right and repeating the last direction got 135. | [Literature review](forecast/research/literature.md) · [Index replication](forecast/research/README.md) |
| Did extra chart indicators improve direction forecasts? | Recent three-way accuracy reached 58.01% against 57.51% for the prior blend. The interval for that difference included zero. Average probability error improved. | [Chart study](forecast/README.md) · [Feature definitions](forecast/extension.md) |
| Could a buyer capture the ranking advantage? | The top tenth rose 60.00% of the time and the bottom tenth 26.50%. About 71% of the gap in log returns had already occurred by the next open. The remaining advantage over a simple reversal screen was uncertain. | [Opening-price audit](forecast/research/README.md#how-much-of-the-ranking-signal-remains-after-the-open) · [Measurements](forecast/research/share_audit.json) |
| Did short holding periods pay? | The original three-, five- and ten-session profit rules made no trades. Related direction rules lost money on average in separate paper accounts. | [After-cost model](forecast/net.md) · [Replay rules](desk/policy.md) · [Original accounts](README.md#what-happened-to-pretend-money) |
| Did longer horizons fix the problem? | Five V5 screens failed to establish a consistent advantage. The 240-session scenarios had a positive mean among completed windows, but fewer than half of mature trades could be scored. Grouped probability estimates trailed the pooled reference. | [Profitability audit](profitability.md) · [Long horizons](forecast/long.md) · [V5 assumptions](forecast/V5.md) |
| Could V6 identify profitable trades? | At its 50% threshold the 20-session model flagged only 37 of 166,800 scored trades. Six of the 37 made money. Lower return-estimation error did little to help buyers find winners. | [V6 comparison](forecast/v6model.md) |
| Did sector momentum, market conditions or a dedicated rise model help? | The top sector-ranked tenth averaged +0.15% net and −0.43% under higher slippage. Volatility error fell 12.6%. The original chart ranking found a higher fraction of winners than the dedicated rise model at the same selection size in the recent test. | [Study design](forecast/research/sector_protocol.md) · [Sector, risk and rise results](forecast/sector.md) |
| Could the app recommend a purchase and duration? | The prototype checked budget, stress loss, company information, liquidity and seven holding periods. Its shortest-passing-period rule has no demonstrated profitability. The quarterly backtest evaluated a separate policy. | [Adviser research](forecast/research/personal_adviser.md) · [Prototype rules](desk/adviser.md) · [Historical handoff](NEPSE-Research-Handoff.md) |

## How to interpret the evidence

- **Availability.** The final archive matched 292 of 308 filing symbols to price histories. It included nine symbols outside the current directory. A submission lag cannot recover missing original versions of revised filings. The price history was familiar from prior experiments. The last two years were a chronological check, with no claim of a fully independent holdout.
- **Execution.** Trades used observed opens, a volume cap, adverse execution costs and delayed settlement. Whole-day volume cannot establish how many shares were available at the open. [Missed attempts](forecast/research/final/missed.csv) count retries as well as skipped entries.
- **Corporate actions.** The primary comparison excludes cash dividends on both sides. Eleven of 19 [reference changes](forecast/research/final/reference_changes.csv) matched dated bonus events. The [distribution check](forecast/research/final/distribution_audit.csv) and separate SHINE adjustment in the [final report](forecast/research/final/README.md#could-missing-dividends-explain-the-gap) quantify known omissions. Actual entitlements, tax lots and total returns remain uncertain.
- **Scope.** The uncertainty interval crossed zero. The evidence fell short of the project's threshold for continuing. It cannot establish that every possible NEPSE strategy will fail. The index comparison is a benchmark and the costed version is hypothetical.

## Reproduction and provenance

The reports, scores and ledgers can be read directly from Git. To reproduce the final numbers in a fresh checkout, use Python 3.12 with the packages in [requirements.txt](requirements.txt). From the repository root run

```sh
python -B -m forecast.research.final_test
python -B -m unittest forecast.research.test_final
```

The [simulation](forecast/research/final_test.py) downloads missing pinned data into the ignored local cache, checks the archived hashes and rewrites the result files. The [audit](forecast/research/test_final.py) independently recomputes cash, fees and tax with decimal arithmetic, checks all daily marks and verifies the filing lag and an earlier ranking with future observations removed. The earlier [index audit](forecast/research/README.md) documents its separate XGBoost dependency.

The [app build guide](README.md#rebuild-and-verify) covers the historical browser application and downloadable kit. A normal build reads the saved data. Issuing forecasts or refreshing market inputs changes the research state. The [forecast ledger](forecast/ledger.md) describes how original issue times and revisions were tracked.

Other retained records include [price sources](desk/feed.md), [data checks](desk/recheck.md), [chart reconciliation](desk/chart_checks.md), [indicator definitions](desk/technical.md), [paper accounting](desk/paper.md), [settlement](desk/settlement.md), [scenario simulation](desk/future.md), [filings](forecast/fund.md), [disclosures](forecast/v6context.md), [economic context](forecast/macro.md) and the [retired roadmap](ROADMAP.md).
