# NEPSE Desk · How far can this go?

> **Historical roadmap.** Development ended on 27 December 2026 after the [final evaluation](forecast/research/final/README.md). The proposals below are retained for context. There is no active development plan.

**The practical ceiling is a NEPSE research and portfolio system that follows each decision from evidence to execution and review.** Its most useful output on some days will be a reason to keep cash. No study gives a defensible maximum accuracy, annual profit or account size. A model can call many small moves correctly and still lose on a few large moves. A figure that matters is what remains after costs, compared with simpler decisions at the same risk.

## What one day could look like

Before the market opens, the system checks fresh quotes, company filings, exchange notices, sector moves and the cash actually available for settlement. It explains which shares to investigate, what would invalidate the idea, how large the purchase could be, the estimated break-even price and how much could be lost. If the opening price jumps, it recalculates before any decision. After the trade it separates market movement, selection, execution costs and timing. With no new evidence it can keep the portfolio unchanged.

## V6 today

The 20-session planner tests one company at a time with 100 hypothetical shares, a cash reserve and a loss allowance measured against a 10% price drop. A positive estimate with at least 50% modeled probability of profit can enter the practice watchlist if affordable, at most 1% of recent median volume, with matching context and no flagged trading or adjustment notice. The allowance is a scenario, never a guaranteed stop. The forecast concerns a next-open purchase and a sale 20 sessions later. The closing price is a cost proxy. Do not sum rows as a portfolio. V5 remains available for other sizes, existing holdings and horizons.

The historical comparison uses regularized price and volume models, separately estimated probability and return, and annual refitting. Company notices and sector financial scores are dated context. We lack enough original, timestamped revisions to evaluate them as model features without hindsight. The V6 ranking has no demonstrated profitable edge. See [the evaluation](forecast/v6model.md) and [the source audit](forecast/v6context.md).

## Development priorities

| Stage | Capability | Evidence required to move ahead |
|---|---|---|
| 1 · Verify | Freeze each daily prediction before the next open. Compare 20-session net results with momentum, all eligible shares, cash and eventually a low-turnover basket. | Count missed dates and rejected trades. Preserve original issue times, prices and revisions. Require independent time records for an audited result. |
| 2 · Improve data | Use licensed quotes and depth, a historical listing directory, corporate actions and timestamped Nepali and English disclosures. | Reconcile against official records. Test that later revisions never change earlier inputs. Measure delays, spreads and fill rates. |
| 3 · Test information | Compare price only, then add financial releases, news and macro information one source at a time. Train by market regime and test on later dates. | Preselect a primary metric and evaluation window. Measure probability calibration, net excess return, drawdown and the effects of multiple experiments. Retain the simpler method when the difference is uncertain. |
| 4 · Manage a portfolio | Size positions jointly across holdings, sectors and correlated risks. Model dividends, available settlement cash, tax lots, price limits, partial fills and exit liquidity. | Simulate the entire account with the same budget and constraints as its benchmarks. Test 0.5% or worse slippage, trading halts, drawdowns, and missed exits. |
| 5 · Assist execution | Send alerts and draft orders for review. Consider authorized broker integration only if available and permitted under applicable NEPSE, SEBON, broker and data terms. | Independent review, account reconciliation, position and daily loss limits, stale-price and duplicate-order blocks, an emergency stop and explicit trade authority. V6 has no order connection. |

## What would earn trust?

Before live consideration, lock the experiment and set a minimum economically useful gain, risk limit and sample size. Require a positive lower 95% confidence bound for excess net return under stressed costs against strong, comparable benchmarks, plus acceptable drawdowns across rising and falling markets. Validate on genuinely new observations. Overlapping 20-session trades share much of the same market risk. Thousands of symbols and simulated paths cannot substitute for time.

Scale depends on liquidity. For example, a stock with 20,000 shares of median daily volume allows 200 shares under an illustrative 1% participation cap. At NPR 400 that is NPR 80,000 before costs. Larger orders can move the price, especially when many investors want to exit together. Measure the impact from authorized order and fill records before estimating capacity.

## Running and auditing

Run `python build.py` from the repository root after installing requirements.txt and Node 18+. Run `python serve.py --port 3000` for the local dashboard. The hosted refresh runs when the page is in use. No continuous monitoring service is implied. Use `python build.py --issue` for a dated build. A regular offline rebuild reads existing records. Keep a persistent copy of forecast/forward6 and the daily source snapshots outside any temporary deployment.

The first issued V6 ranking per close is retained locally, including the model digest. Refresh attempts to update disclosure context. A source mismatch pauses watchlist eligibility. The model weights remain frozen. The next recorded session's 10:30 Nepal cutoff determines on-time status. Score at the open 21 sessions after the signal, with the same path checks and costs as the model. For each date, compare the top tenth, recent winners and all eligible shares on available outcomes. The ledger evaluates rankings independently of budget and disclosure filters. The report can change with later price corrections or loss of older bars. The local journal is not independently certified. A new model digest starts a separate comparison.
