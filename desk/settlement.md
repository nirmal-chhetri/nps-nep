# Stricter virtual replay

Enable these assumptions when creating a new account with `Paper.create({mode:'replay',strict:true,day,cash})`. Existing accounts without this flag retain the original rules. Forward practice is unchanged. Never add the flag to a saved account with no settlement history. Create a new replay instead. Keep the historical calendar fixed throughout a replay so that session indices retain their meaning.

## When shares and cash become available

[CDS and Clearing Ltd](https://cdsc.com.np/cmsettlementprocedure) schedules funds and securities payout for the second working day after a transaction. The simulator counts **two later archive sessions** as an approximation. Actual settlement holidays, broker arrangements and bank credit times can differ. This is a conservative experiment and does not establish a legal restriction on every earlier sale.

- A purchase filled at session 1’s open cannot be sold at session 2’s open. At session 2’s close, the shares can be reserved for sale at session 3’s open.
- A sale filled in session 3 creates a receivable for the net proceeds after fees and modeled tax. It counts toward equity immediately. It becomes available in session 5. A new order cannot reserve that money before release.
- Every purchase has a lot with its fill day and quantity. Partial sales consume the oldest eligible shares first. The earliest remaining lot sets `firstDay`. Costs and assumed tax still use the weighted average purchase price as described in [the account model](paper.md).
- `Paper.summary(s).cash` includes unsettled receipts. Spendable cash is `available`, equal to cash less `unsettledCash` and pending purchase reservations. Each position’s `available` is its unreserved quantity eligible for **the next open**. A frozen position has zero available shares.

## When an order cannot fill

The simulator attempts only the next archive session’s open. Missing or invalid bars, duplicate dates, zero volume and possible reference changes cancel the affected order. A missing bar temporarily retains the old mark. A suspected price adjustment freezes a holding until reset.

A session with just one recorded price permits no fills. For other valid bars, purchases and sales together can fill at most **1% of reported daily share volume per symbol per account**. The 1% ceiling is a research assumption. Orders are tested in submission order. Each either fills completely or is cancelled or rejected. Only completed fills consume volume. Unfilled orders release their reservations and never roll forward. Valid closing prices still mark holdings on single-price or low-volume days.

These filters use the completed day’s high, low, volume and price comparison. That information was unavailable at its open. Replaying the result is a retrospective sensitivity test with potential selection bias. A valid bar cannot establish available opening liquidity, queue position or an actual execution.

Run `node test_settlement.js` for the settlement checks and `node test_paper.js` and `node test_strategy.js` for the original account checks. The engine uses virtual balances only.
