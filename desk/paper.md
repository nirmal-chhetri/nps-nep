# Virtual account engine

This sandbox uses pretend NPR. It has no broker connection, payment mechanism, credentials, network calls or storage access. It only updates a plain JavaScript account from supplied prices and dates. The caller may save that account as JSON. Resetting creates a fresh account. Keep replay and forward accounts under separate storage keys.

## What a fill means

- **Replay** advances one archive session at a time. An order submitted at the displayed close can fill at the next session’s recorded open. The position then uses that session’s close for valuation. Times of 11:00 and 15:00 in Nepal are simulation labels for daily bars. They do not identify the precise trade times.
- **Forward practice** uses a later observation supplied by the dashboard. Its source timestamp must be strictly later than the order submission and no later than the supplied clock. Receiving an old quote today cannot fill a new order. The first eligible quote for that symbol supplies the simulated price. Delayed quotes can leave orders pending for hours or days.
- **Missing prices** cancel an affected replay order and release its reservation. The last comparable position value stays visible with a warning until two adjacent valid sessions are available. At archive end, advancement throws and a pending order may still be cancelled.
- **Possible adjustments** interrupt replay when the close-to-close move and the archive’s stated change differ by more than 0.02 percentage points, or a reference close conflicts. This is a retrospective data-quality filter that requires the completed bar. It can affect which observations are included. An affected holding stays frozen at the last comparable mark until reset. No bonus shares, dividends or split ratios are invented. Forward observations require the caller to flag a known break explicitly.

Source labels are supplied by the dashboard. A syntactically valid timestamp cannot verify a publisher’s accuracy. A delayed last trade is not necessarily the official closing price.

## Cash and accounting

Orders use positive multiples of ten shares. Each pending buy reserves its estimated price including slippage and the fee from `Engine.fees`. Each pending sale reserves shares already held. A later price jump can cause rejection if the fill would consume cash reserved for another order. No partial fills, borrowing or short positions are simulated. Cancelling has no fee.

Slippage raises simulated purchase prices and lowers sale prices. Defaults are 0.2% slippage on each side and 10% assumed tax on positive sale gains. Account settings can override these assumptions. The engine uses weighted average purchase prices before fees for tax. Remaining position cost includes purchase fees. Partial sales release a proportional amount of that cost. Each fill incurs one fee, and gross amounts, fees and tax are rounded separately to the nearest paisa.

Equity equals cash plus marked holdings. Realized profit deducts sold acquisition cost, sale fees and tax. Unrealized profit compares holdings at their latest mark with remaining cost and excludes any hypothetical future exit charges. Cash from a simulated sale becomes available immediately. The sandbox omits settlement delays, order queues, liquidity constraints, market impact and individual tax circumstances.

## Integration

Load `engine.js` before `paper.js`, or use `require('./paper.js')`. All times are epoch milliseconds. Pass the clock explicitly. Assign each returned state. Invalid requests throw without mutating the original account.

| Method | Purpose |
| --- | --- |
| `Paper.create({mode, cash, day, tax, slip})` | Start or reset. Use `'forward'` or `'replay'`. Replay requires a calendar index. Rates are decimal fractions. |
| `Paper.at(date)` | Convert an ISO date to the simulated Nepal close. |
| `Paper.submit(s, {symbol, side, qty, price, time, source}, now)` | Queue a `'buy'` or `'sell'`. Supply the displayed price and its time. For replay use the current archive close and `Paper.at(tape.cal[s.day])` as both timestamps. |
| `Paper.cancel(s, id, now)` | Cancel a pending order. |
| `Paper.tick(s, {symbol, price, time, source}, now)` | Apply a forward quote. Older and duplicate observations are ignored. Optionally set `broken: true` to flag a reference issue. |
| `Paper.advance(s, tape)` | Advance one session using the bundled archive format. |
| `Paper.estimate(s, side, qty, price, basis)` | Estimate gross, fee, tax and net purchase cost or sale proceeds. Supply the holding’s gross average price as sale basis. |
| `Paper.summary(s)` | Return spendable and reserved cash, holdings, pending orders, fees, taxes, warnings, equity and profit. Full order and fill records remain on `s.orders` and `s.fills`. |

Run `node test_paper.js` in this directory. Tests use a browser-like JavaScript environment without network or storage APIs, synthetic timing and accounting cases, and the last pair of sessions in `market.json`.
