# NEPSE fundamentals on 17 December 2026

At 16:03:43 Kathmandu time, **221 of 285** shares had a usable comparison. A score of 80 means the average of two percentile ranks was 80. It gives no probability of a price rise. This exploratory quality and value comparison draws inspiration from NI31. Its rules are independent and have no demonstrated forecast value.

## How comparisons work

Use the latest fiscal quarter by Nepali year and quarter. Every attached document requires a submission date strictly before the market date. The latest date is shown. A filing older than 120 days, ambiguous most recent record, nonpositive book value, missing EPS, conflicting profit and EPS signs or absolute EPS exceeding book value disqualifies a comparison. Losses are allowed. Require a current trade and continuous prices from filing through the snapshot. A mapped adjustment notice since filing or a discrepancy over 0.02 percentage points between reported and computed daily returns blocks comparison.

Within a sector and identical fiscal period, require five qualifying firms including the subject. Average the percentile ranks of reported EPS divided by net worth per share and net worth per share divided by closing price. The lowest rank scores 0 and highest 100, averaging ties. The display shows price divided by book value for familiarity. EPS relative to book is a profitability proxy. EPS annualization, provisions and accounting policies can differ. Small groups give coarse rankings.

## What can be reproduced

The [source commit](https://github.com/Shubhamnpk/yonepse/commit/90985e18d16ec77fac77ea7fd9b293d28ca95685) is timestamped 04:25:11 UTC on 17 December. This third-party mirror contains the following records for symbols in the current universe.

- [Financials](https://raw.githubusercontent.com/Shubhamnpk/yonepse/90985e18d16ec77fac77ea7fd9b293d28ca95685/data/company/financials.json) match the financial SHA-256 recorded by the market build. There are 4,170 dated quarterly rows from 14 June 2021 through 16 December 2026.
- [Exchange messages](https://raw.githubusercontent.com/Shubhamnpk/yonepse/90985e18d16ec77fac77ea7fd9b293d28ca95685/data/notify/exchange_messages.json) contain 36 adjustment notices with matching symbols. Naive timestamps are interpreted in Nepal time. Reference and prior amounts are parsed from free text and are informational. A publication timestamp does not establish the effective trading date. The feed is incomplete. No prices or quantities are rewritten.
- [Dividend history](https://raw.githubusercontent.com/Shubhamnpk/yonepse/90985e18d16ec77fac77ea7fd9b293d28ca95685/data/dividend/history.json) contains 881 prior announcements including 806 prior dated book closures. These counts describe coverage only. They cannot establish approval, payment or entitlement.

The cutoff applies to this single snapshot. Submission dates can differ from publication dates. Revised filings, missed actions before filing, symbol changes and delistings remain unresolved. Historical backtests need archived release versions, historically eligible symbols and verified adjustment dates. Keep these scores out of all earlier sessions.

Run `python forecast/fund.py` from the lab folder to retrieve the inputs and regenerate the snapshot. The script refuses mismatched document hashes and cutoff dates. For another day it selects the latest financial commit by the build cutoff. Verify the date and market digest before reusing an existing file. Run `python forecast/test_fund.py` for offline synthetic tests. Source and market hashes are in `fund.json`.
