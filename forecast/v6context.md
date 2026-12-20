# Dated company news for NEPSE paper signals

The 18 December 2026 market build at 16:40:30 Nepal time covers 285 shares. A public YONEPSE archive commit dated 16:05:18 Nepal time supplies 297 company disclosures and 25 exchange messages for 162 symbols over the prior 30 calendar days. Twenty symbols have a price adjustment notice. The gap between the commit and market build means late announcements may be missing.

## Source and timing

The pinned inputs are [company disclosures](https://raw.githubusercontent.com/Shubhamnpk/yonepse/2cb294a3f2b4911b97d0d0bf98ec294d49eb2f03/data/notify/disclosures.json), [exchange notices](https://raw.githubusercontent.com/Shubhamnpk/yonepse/2cb294a3f2b4911b97d0d0bf98ec294d49eb2f03/data/notify/exchange_messages.json) and [financial filings](https://raw.githubusercontent.com/Shubhamnpk/yonepse/2cb294a3f2b4911b97d0d0bf98ec294d49eb2f03/data/company/financials.json). This third-party archive may contain omissions, backfills or revisions. The observed timestamp is the repository commit time. Actual public availability may differ.

Match the supplied symbol exactly. Require a publication timestamp at or before the commit and a commit at or before the build. Interpret timezone-free timestamps in Nepal time. Deduplicate by feed and notice ID and sort newest first. Show the original headline as plain text. Links point to exchange attachments when available or the archived feed. Attachment contents and availability have not been independently verified.

Use this frozen context only for paper signals issued at or after the cutoff on the matching market snapshot. Hide it in earlier replay. The output records source and market SHA-256 hashes. Rebuild on each new snapshot. Empty results indicate no matching records in the archive.

## Interpretation

Each event has one topic based on headline keywords in English or Nepali. A dividend heading can include a decision against paying a dividend. A trading-status notice can describe an earlier suspension. The adjustment flag means a dated notice was seen in the window. It does not establish an effective date or adjust holdings. For example, LLBS notice 208900 was published at 15:42:22 on 18 December. The associated pre-adjustment comparison is withheld.

The financial file matches the hash in the market build. We reran the [fundamental comparison](fund.md) in memory for this date. It excludes same-day filings and withholds unsafe comparisons. The 219 valid scores compare profitability and book value relative to price within the same sector and quarter. They carry no implication for next-session direction. Events and comparisons never modify forecasts, rankings or simulated orders.

Run `python forecast/v6context.py` from the lab folder to rebuild, then `python forecast/test_v6context.py` to check timestamp gates, symbols, duplicate handling, links and snapshot integrity.
