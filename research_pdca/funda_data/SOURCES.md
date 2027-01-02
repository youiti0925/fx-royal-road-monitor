# 出どころ(2026-12-29 取得。ログイン・フォーム・APIキーなし)

各行の URL は CSV の source / url 列。取得の全記録(HTTP 状態つき)は cache/_log.tsv。

- **bea.gov** — news/archive (GDP, Personal Income 2022-2026) と各公表ページ — US GDP・PCE の日付と時刻
- **census.gov** — economic-indicators/calendar-listview-{2022..2026}.html — 小売売上高の日付と時刻
- **federalreserve.gov** — newsevents/speech|testimony/{年}、newsevents/pressreleases/monetary*、releases/h10/hist/dat00_{ja,eu,uk,al,ca,sz}.htm、releases/h10/summary/jrxwtfb_nb.htm — 講演・証言、FOMC声明、為替・ドル指数
- **boj.or.jp** — en/mopo/mpmdeci/state_{年}、en/about/press/koen_{年}、about/press/kaiken_{年}、en/statistics/tk/yoshi、en/statistics/outline/exp/tk/faqtk.htm(短観 8:50) — 声明、講演、会見、短観
- **mof.go.jp** — english/policy/international_policy/reference/feio/foreign_exchange_intervention_operations.csv — 為替介入
- **e-stat.go.jp** — stat-search/files(tstat=000001150147, tclass1=000001150149)、release-calendar/statistics/00200573 — 日本CPIの公表日と 8:30(指定一覧にないドメイン)
- **esri.cao.go.jp** — en/sna/data/sokuhou/files/{年}/toukei_{年}.html、jp/sna/kouhyou/kouhyou_top.html(8時50分) — 日本GDP
- **(既存)** — research_pdca/events/events.csv — NFP・CPI・FOMC・日銀・ECB・BOE の日時(出どころは同ファイルの source 列)
