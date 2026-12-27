# Final decision on the NEPSE stock picker

**Stop.** In a five-year historical reconstruction the quarterly strategy turned
NPR 1,000,000 into **NPR 980,035.93**. The NEPSE price index finished at the
equivalent of **NPR 1,081,834.78**. Even an illustrative index purchase and sale
charged retail trading costs and tax finished at **NPR 1,066,770.76**. Only the
drawdown test passed. The case for using real money failed.

This is the last test of the proposed investment approach. It evaluates the
medium-term fundamental rule in the [frozen protocol](../final_protocol.md).
It does not retroactively score the web app's Yes/No prompts or claim to
rule out every possible NEPSE strategy. No UI or production signals changed.

## What happened to the money

From the 16 December 2021 close to the 17 December 2026 close, 1,156
observations. The opening balance is before the first account charge.
Dividends in cash are excluded on both sides.

| Measure | Quarterly portfolio | NEPSE price index |
|---|---:|---:|
| Cumulative return | −2.00% | +8.18% |
| Compound annual growth | −0.40% | +1.58% |
| Largest decline from a prior high | −19.12% | −38.42% |
| Last two anniversary years | −3.88% | −2.38% |
| From 14 September 2022, the close before the first purchase | −1.98% | +29.76% |

NEPSE moved from 2,376.74 to 2,571.24. The uninvested early months helped
the strategy in a falling market. The first three reviews found no qualifying
group. The first buy was 15 September 2022. Average daily equity exposure
was 39.14% over the full period and 46.88% from the first purchase.
That limited losses but also limited participation in the recovery.
The drawdown difference cannot be attributed solely to better stock selection.

| Anniversary windows | Portfolio | Index | Difference in percentage points |
|---|---:|---:|---:|
| 16 Dec 2021 to 15 Dec 2022 | −3.47% | −20.79% | +17.32 |
| 15 Dec 2022 to 17 Dec 2023 | +4.20% | +7.42% | −3.22 |
| 17 Dec 2023 to 17 Dec 2024 | +1.37% | +30.24% | −28.87 |
| 17 Dec 2024 to 17 Dec 2025 | −4.39% | −0.31% | −4.08 |
| 17 Dec 2025 to 17 Dec 2026 | +0.53% | −2.07% | +2.60 |

The portfolio won two of five windows. Its biggest shortfall was in the
year to December 2024. Of 71 closed investments, 28 made a net profit.
The account ended fully settled with no holdings or write-offs.
There were 29 skipped buys, 119 failed daily sale attempts due to fill
conditions and 252 due to the assumed bonus lock. These are attempts,
so a delayed sale can appear repeatedly.

## Where the gain went

The 71 buys at recorded opens totaled NPR 5,721,593.00. The 71 sales at
recorded opens totaled NPR 5,789,459.70. The difference on those same fills
was **+67,866.70**, already smaller than the index gain of NPR 81,834.78.
This accounting comparison holds trade sizes fixed. It is not a rerun with free trading.

| Deduction | NPR |
|---|---:|
| Broker commissions | 39,368.48 |
| Adverse execution at 0.2% per side | 23,022.11 |
| Tax on positive realized gains | 19,413.54 |
| Depository transfers | 3,550.00 |
| SEBON fees | 1,726.64 |
| Five annual DEMAT and MeroShare allowances | 750.00 |
| **Total modeled costs** | **87,830.77** |
| **Net loss** | **19,964.07** |

All costs above enter the account as trades occur or at annual renewal.
The index is a price reference. The secondary +6.68% costed index comparison
assumes one fractional index position with a single entry and exit, the same
slippage, slab fees, levy, DP, annual account expense and long-term gain tax.
It is an illustration. No matching investable index fund or tracking costs
were assumed. The strategy trailed this proxy by **NPR 86,734.83**.

## Decision checks and robustness

The portfolio failed positive growth, the two-point annual lead, three annual
wins, the last-two-year lead, the first-deployment lead, the execution stress
test and the uncertainty test. The 95% paired block interval for average daily
log growth relative to NEPSE was **−6.67 to +5.83 basis points**. Its overlap
with zero means the sample cannot establish a reliable advantage or a permanent
disadvantage. Statistical significance was never required to stop spending time
on an unproven strategy.

| Same investment rule, different accounting assumptions | Ending NPR | Return |
|---|---:|---:|
| Primary, matched bonuses | 980,035.93 | −2.00% |
| Stress, 0.5% adverse execution each way and 10% tax on gains | 943,927.38 | −5.61% |
| No share count adjustments | 828,397.99 | −17.16% |
| All reference changes treated as immediate fractional adjustments | 988,911.42 | −1.11% |

The raw-share run wrote off NPR 72,915 still held at the end. It is a
pessimistic diagnostic. The fractional run can wrongly grant value on rights
issues. None of these alternatives selected new model parameters. Their
cash constraints and lock periods can produce different fills.

## Research and test design

[Piotroski's financial statement study](https://www.ivey.uwo.ca/media/3775523/value_investing_the_use_of_historical_financial_statement_information.pdf)
motivated testing accounting strength alongside valuation.
[Research on Nepalese firms](https://www.ijsrp.org/research-paper-1119.php?rp=P959361)
found a negative book-to-market relationship in parts of its small sample,
a reason to be skeptical of a simple cheapness signal.
[Faber's moving-average research](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461)
motivated scaling exposure during weak markets. These are motivations for a
new rule. Their published returns were not used.

At a quarterly close, rank profitable companies within a common fiscal
quarter by book value relative to price, EPS relative to book and year-over-year
change in EPS relative to book. Missing growth receives a neutral rank.
The first investable cohort had no prior-year pairs. Require ten qualifying
peers. Select up to two per sector and ten in total, reduced to five below
the 200-session NEPSE moving average. Target 10% of decision wealth per
new name, with a volume cap. Keep continuing selections at their existing
size. Exits begin at the next open. Purchases wait for the fourth open.
A pending exit stays pending until filled. Cash earns zero. The [protocol](../final_protocol.md)
specifies all thresholds, dates and the stopping rule.

### Inputs, cost sources and limitations

- [Archived price and index data](https://github.com/binayabaral/nepal-market-data/tree/0430bf42ea16e0cfb3b4011a06518963fc80ce5b/data/nepse)
  and the [financial and distribution archive](https://github.com/Shubhamnpk/yonepse/tree/90985e18d16ec77fac77ea7fd9b293d28ca95685/data)
  were hash checked. The price archive includes 292 of 308 filing symbols,
  including nine outside the current Desk directory. Sixteen lack matching
  histories. Sector classifications use the later directory, with a shared
  unknown group. Survivorship, restatements and symbol changes can bias the
  results. We used a seven-day lag after the latest submission on a report,
  rejected inconsistent fiscal years and recomputed scores at each review.
  The archive does not recover the original release versions. Prior project
  studies explored these prices. The last two years are a chronological
  diagnostic and cannot serve as genuinely unseen data.
- [Earlier commission slabs](https://www.sharesansar.com/newsdetail/board-decides-to-decrease-the-commission-rate-2020-12-25)
  and the [May 2024 change](https://www.sharesansar.com/newsdetail/sebon-to-enact-revised-commission-rates-for-stockbrokers-implementation-begins-today-2024-05-14)
  inform the fee model. [Broker pricing](https://shubhakamanasecurities.com/en/pricing)
  supports the 0.015% levy, minimum commission and annual NPR 100 plus NPR 50
  allowances. We charged [NPR 25 for each transfer group](https://pahilolagani.com/learn/nepse-broker-commission-and-sebon-charges)
  on each side. Settlement follows [CDSC T+2](https://cdsc.com.np/cmsettlementprocedure),
  with an extra session before spending the proceeds at an open. A liquid
  full day cannot guarantee the opening fill or the assumed spread.
- Resident individual CGT uses the [July 2026 rate change](https://www.fiscalnepal.com/2026/07/16/26974/new-cgt-rates-on-shares-real-estate-take-effect-friday/)
  and the [September reduction](https://www.sharesansar.com/newsdetail/capital-gains-tax-rates-reduced-decision-published-in-gazette-2026-09-22).
  Rates use the sale date, with no cross-trade loss offset. No sale falls
  in the disputed days around the September effective date. Tax basis
  approximates a single purchase lot plus broker and SEBON fees. Broker
  WACC corrections, separate bonus tax lots, dividend withholding and
  personal bank or financing costs cannot be reconstructed. Funding is
  assumed free. Costs are modeled estimates, not a broker statement.
- Of 19 price-reference changes, 11 matched dated bonus events.
  The [price-adjustment mechanism](https://www.sharesansar.com/newsdetail/this-is-how-share-price-is-adjusted-after-issuance-of-bonus-right-share)
  differs between bonus and rights issues. Only matched whole bonus shares
  entered the primary ledger. The enlarged position was held for at least
  60 sessions after adjustment. This can delay an entire sale. Missing
  payments, rights proceeds, merger terms and actual credit dates remain
  uncertain. No reliable total-return index was reconstructed.

### Could missing dividends explain the gap?

This is a coverage audit after the run. It does not alter the fixed test.
The [13 dated distribution matches](distribution_audit.csv) amount to about
NPR 10,370 gross if every holding qualified and every share had NPR 100 par.
A [separate SHINE notice](https://merolagani.com/NewsDetail.aspx?newsID=131003)
and [reported adjustment](https://english.insurancekhabar.com/share-price-of-3-companies-adjusted-in-nepse-which-one-is-how-much-2/)
support a 6% bonus and 10% cash distribution with September 2026 closure
missing from the pinned dividend table. On 140 shares that would add
NPR 1,400 gross cash and eight whole shares worth NPR 3,264 at the
recorded NPR 408 exit open if instantly sellable. Even adding these three
amounts only to the strategy, with zero additional tax or sale fees, yields
about NPR 995,070. That still trails both benchmarks. This check is
illustrative and cannot bound the value of all missing distributions.

## Audit trail

[Machine-readable results](results.json) · [Decisions](decisions.csv) ·
[All ranks](ranking.csv) · [Trades](main_trades.csv) · [Daily balances](daily.csv) ·
[Missed attempts](missed.csv) · [Reference changes](reference_changes.csv) ·
[Stress ledger](stress_trades.csv) · [Raw ledger](raw_trades.csv) ·
[Fractional ledger](continuity_trades.csv)

From the project root with the project's Python dependencies installed,
run `python -B -m forecast.research.final_test` and then
`python -B -m unittest forecast.research.test_final`. Missing pinned
inputs are cached under `.venv`. The [simulation](../final_test.py) and
[separate audit](../test_final.py) check original archive opens and index
levels, cash and pending settlements each day, quantities, rates, realized
gains and closing positions. A truncated-history check reproduces the
June 2024 ranking. Repeated runs returned identical results.
