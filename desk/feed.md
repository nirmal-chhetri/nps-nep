# NEPSE feed verification

**16 December 2026, Kathmandu time.** Two community sources had same-day prices. No public minute-level API with verified exchange rights and measured delivery delay was found. Checks occurred after market close.

## Available research data

| Source | Observation and limits |
| --- | --- |
| [Binaya Baral](https://github.com/binayabaral/nepal-market-data) · [daily CSV](https://raw.githubusercontent.com/binayabaral/nepal-market-data/HEAD/data/nepse/ACLBSL.csv) | The ACLBSL file [updated at 16:01](https://github.com/binayabaral/nepal-market-data/commit/363ead24e1383ac7235db74a233154726ec68a6a) with a 16 December close of NPR 721 and volume of 1,673. Daily prices come from ShareSansar. The session date can precede publication. Prices are unadjusted, status is a placeholder and days without trades can be absent. |
| [YONEPSE](https://github.com/Shubhamnpk/yonepse) · [hourly JSON](https://raw.githubusercontent.com/Shubhamnpk/yonepse/HEAD/data/market/live.json) | At 23:30:24, 357 rows dated 16 December matched ShareSansar last prices. Another 14 were older fund entries. Recent [file commits](https://github.com/Shubhamnpk/yonepse/commits/HEAD/data/market/live.json) were at 14:05:29, 15:05:04 and 16:05:00. The [Pages mirror](https://shubhamnpk.github.io/yonepse/data/ltp/manifest.json) still showed 9 December. Keep per-symbol timestamps and reject older replacements. Timestamp fields lack a verified timezone. |

Retain [Baral’s](https://github.com/binayabaral/nepal-market-data/blob/HEAD/LICENSE) and [YONEPSE’s](https://github.com/Shubhamnpk/yonepse/blob/HEAD/LICENSE) MIT notices when using licensed material. Both are unofficial. Their licenses cannot establish upstream exchange rights.

## Public display and timing

[ShareSansar](https://www.sharesansar.com/today-share-price) showed 357 mixed instruments at 23:27:13 and [NEPSE Trading](https://nepsetrading.com/live-market) showed 280 at 23:27:42. All 278 shared symbols agreed on last price and volume. They may share upstream data. Neither table exposed a precise quote time. [ShareSansar](https://www.sharesansar.com/terms-and-conditions) cautions about delays. NEPSE Trading claims minute refresh with up to one minute of lag. Its [terms](https://nepsetrading.com/terms) reserve ownership.

[MeroLagani](https://merolagani.com/LatestMarket.aspx) showed 15:00, about 8 hours 27 minutes before observation assuming Nepal time. Its [terms](https://merolagani.com/Disclaimer.aspx) prohibit automated collection. [NepseAPI-Unofficial](https://github.com/surajrimal07/NepseAPI-Unofficial) excludes production trading and cautions against financial decisions. The hosted service returned HTTP 403. [NEPSEAPI documentation](https://nepseapi.com/docs) was under construction.

## Exchange authorization

[SEBON’s exchange directory](https://sebon.gov.np/intermediaries/stock-exchange) lists info@nepalstock.com. Its validity field is dated. [NEPSE](https://www.nepalstock.com/) and the [daily price page](https://www.nepalstock.com.np/today-price) returned HTTP 503 here. ShareSansar reported [2022 applications](https://www.sharesansar.com/newsdetail/30-day-application-deadline-for-users-who-want-to-use-nepses-api-data-usage-what-are-the-rates-to-get-access-to-api-2022-11-07) and [one 2023 agreement](https://www.sharesansar.com/newsdetail/nepse-begins-commercial-sale-of-official-statistics-2023-05-23). Current fees and eligibility remain unconfirmed.

Confirm permitted use, timing, caching, display and redistribution with the provider. Use the contracted endpoint and server-side credentials. Check session dates and [instrument types](https://cdsc.com.np/isinscrip). Preserve publication, event and receipt times separately. Label delayed snapshots and surface stale or missing records.
