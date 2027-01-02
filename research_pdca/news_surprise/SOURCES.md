# Sources (tried 2026-12-27; no key, sign-up or log-in; requests carried no personal or project details)

## Used
- Forecast + actual: https://huggingface.co/datasets/Ehsanrs2/Forex_Factory_Calendar/resolve/main/forex_factory_cache.csv
  (68,231,084 bytes, sha256 f4e92bca4168cfe6e4598d3d2a69ac933dfd6c7c94550e056498a418e3efaf5e). USD rows of the wanted events,
  2022-01..2024-01, kept in `data/ff_usd_2022_2024jan.csv`. The card says MIT; it is a third party's scrape of Forex Factory,
  whose own site answers automated requests with 403. Terms for reusing that content were not verified. The other Hugging Face
  copies seen (oprizzle, Tropstan) show the same file id, so they are not a second source.
- Release dates: https://alfred.stlouisfed.org/release/downloaddates?rid=9&ff=txt (retail) -> `data/release_9.txt`;
  rid=10, rid=50 copied from `../yucheru_claims/data/`.
- First-print actuals: https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=<IDS>&vintage_date=<release day> for CPIAUCSL,
  CPILFESL, CPIAUCNS, PAYEMS, UNRATE, RSAFS, RSFSXMV -> `data/alfred/`, result `tables/actual_check.csv`.
- Forecast spot checks (web search only, 3 releases): 2022-09-13 CPI (Desjardins note), 2022-11-10 CPI (core 0.5 expected),
  2023-02-03 jobs (185-187k reported; file 193k). Results pages: fortune.com/2022/09/13/inflation-cpi-august-rose/,
  desjardins.com/en/savings-investment/economic-studies/united-states-cpi-september-2022.html,
  cnbc.com/amp/2023/02/03/jobs-report-january-2023-.html. The other forecasts are not checked against a second source.

## Tried, not usable
- https://nfs.faireconomy.media/ff_calendar_thisweek.json (repo loader): this week only. `..._lastweek.json`: 404.
- https://www.forexfactory.com/robots.txt and /calendar?week=jan8.2023: 403. Not pursued.
- https://www.cmegroup.com/robots.txt and an Econoday page (would have given core CPI y/y consensus): 403, terms forbid
  scripts. Not pursued.
- https://api.github.com/repos/epsoft/dataset-forexfactory: not allowed by this session's GitHub scope (its README range ends
  2023-03 anyway). Not pursued.
- Repo `data/calendar/ff_weekly.json`: one week of May 2026, forecast/previous only, no actual; no past weeks.

## Not obtained
- Core CPI y/y consensus: not in the calendar file, no other source found. Nothing filled from memory.

## Prices
- Repo `data/ohlc/fxcm_m1` USDJPY, reading stops before 2024-02-01. `fxcm_m1_holdout`, `fxcm_m1_old` not opened.
- Gap check: https://candledata.fxcorporate.com/m1/USDJPY/2023/27.csv.gz -> 200, 71 bytes, header only. Saved as
  `data/ohlc/fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz`. Weeks 26 and 28 have data.
