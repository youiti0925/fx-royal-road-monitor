# Sources (retrieved 2026-12-27, public, no key)
- His claims: ../../docs/research/youtube_methods/yucheru/REPORT.md (no video watched).
- DFII10, SP500, NIKKEI225: https://fred.stlouisfed.org/graph/fredgraph.csv?id=<ID>&cosd=2021-01-01&coed=2024-01-31 -> data/<ID>.csv
- CPI and jobs release dates: https://alfred.stlouisfed.org/release/downloaddates?rid=10&ff=txt and rid=50 -> data/release_10.txt,
  release_50.txt (only 2022-01..2024-01 lines kept).
- FOMC dates: from memory (assumption). Checked only by size: median 30-minute range 62 pips vs 10 on other days at 14:00 NY.
- US holidays: from memory (assumption), listed in PLAN.md.
- Prices: repo data/ohlc/fxcm_m1 USDJPY 2022..2024, read stops before 2024-02-01. Holdout and old folders not opened.
