# Nepal Rastra Bank economic context

For the 17 December 2026 end of the market file, the most recent English monthly report found in the NRB series covered **mid-November 2026**. NRB [listed the four-month release on 15 December](https://www.nrb.org.np/category/current-macroeconomic-situation/?department=red&fy=2083-84&subcategory=four-months). The [five-month listing](https://www.nrb.org.np/category/current-macroeconomic-situation/?department=red&fy=2083-84&subcategory=five-months) had no later English release when checked on 18 December.

The [original report](https://www.nrb.org.np/contents/uploads/2026/12/Current-Macroeconomic-and-Financial-Situation-EnglishBased-on-Four-Months-data-of-2026.27.pdf) gives the following percentages. The two growth figures compare against a year earlier. The banking figures are levels.

| Measure | % | Location |
| --- | ---: | --- |
| Consumer price inflation | 6.08 | p. 2, paragraph 1 |
| Private sector credit growth across banks and financial institutions | 8.8 | p. 8, paragraph 47 |
| Weighted average commercial bank lending rate | 6.23 | p. 9, Table 5 |
| Weighted average commercial bank deposit rate | 3.03 | p. 9, Table 5 |
| Weighted average interbank rate | 2.75 | p. 9, Table 5 |
| Average commercial bank base rate | 4.62 | p. 9, Table 5 |

## Dates and scope

The `period` describes the observation, `date` records NRB publication and `asof` is the market cutoff. NRB lists a day without a time, so the first permitted date is 16 December in Kathmandu. A cutoff on or before 15 December returns no indicators. The report's main heading, release date, NRB listing and body agree. The extracted cover text also contains older 2025 template text. The figures come from the body.

This is a retrospective reconstruction of one public release. `retrieved_at` records when the bytes were fetched, after the cutoff. The SHA-256 digest identifies those bytes. It cannot prove that the publisher had never revised them. Keep this context separate from forecast inputs and historical scoring. The release provides no evidence about its usefulness for forecasting individual shares.

## Reproduce

From the forecast directory run `python3 -B macro.py` with internet access and Poppler's `pdftotext` installed. It reads the local market end date, checks the official listing, verifies the pinned PDF digest, extracts the six figures and writes `macro.json`. The retrieval timestamp changes on each run. Run `python3 -B test_macro.py` for five offline checks.

The script handles this reviewed release only. For later market dates, check subsequent NRB listings and review each new publication, reporting period, PDF digest and table layout before updating the snapshot. Preserve prior vintages separately if building a historical series.
