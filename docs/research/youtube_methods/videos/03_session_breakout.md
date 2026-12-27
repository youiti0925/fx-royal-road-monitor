# Session / time-range breakouts (JP and EN written pages)

## M18 FX手法検証チャンネル — London momentum (USDJPY 1h)
- Video youtube.com/watch?v=ENrGqVGTfVs (1,406 views, "2mo ago"; NOT opened). Rules from author page regimag.jp/media/fxmethod/ (text + shots/london_momentum_chart.png).
- Once a day at London 8:00 (17:00 JST, 16:00 summer). All of: momentum over last 6 bars; opposite to previous day; ATR <= 40 pips; a swing high/low exists. Market order.
- Stop: just beyond the swing (+0.1 ATR). Breakeven at +1R. No target; trail 1 ATR hourly; max 240 bars; one position.
- Claimed backtest 2016-01..2026-07: 1,049 trades (~0.4/day), win 46.4%, PF 1.58, max DD 15.9%, 1% risk 100万->956万. Seller of the EA (29,700 yen). Not independently verified.
- Left to define: "momentum", "opposite to previous day", swing definition.
## M19 same seller — "single penetration"
- First pullback (38.2-61.8%) after a strong trend, 1h direction, 5-min entry. Stop/target members-only. shots/single_penetration_chart.png. Claims PF 2.65. Close to tested half-pullback.
## M20 yuzu_fx_trade — Gate Breaker T→L
- tradingview.com/script/xPxcH13s/ (Jun 2, year not shown). Page text.
- Tokyo range 09:00-15:00 JST; London 08:00-17:00 London: first 15-min CLOSE beyond range -> enter next open. Stop: other side of range. No target: exit at London close (optional trail: starts +5, 5 pips). Max 1/day. No results; spread not modelled.
## M21 humayunmha — Liquidity Sweep Breakout
- tradingview.com/script/MN4tJCT5/ (2025-08-26). Text. 3-min JPY pairs. Reference "magic candle" 5:54 AM PKT (=9:54 JST). Checkpoints 6:30 then every 15 min to 8:30 PKT: clean break of that candle's range. Stop: opposite Tokyo session high/low. Target 1.5R. Max 1/day. No results.
## M22 正太郎 (fx-winwin.com/easy-break/) — box-width breakout
- Box: first London hour, or Tokyo 9-15 JST. Break in either direction; stop = one box width, target 1x or 2x width; flat at date change; max 1 long + 1 short/day. Text + chart (shots/winwin_time_range_break.png).
- His 2-month test on EURUSD/GBPUSD: mixed (-264 to +412 pips). Not USDJPY.
## M23 tasfx.net (2013-06-27) — Tokyo range break
- Entry at 19:00 JST did better than 15-16h; stop 20 / target 80 / close end of day (or breakeven after +stop, close 03:00). EURUSD only: profitable 2010-13, long-term poor. Text only.
## M24 Samuele Libetti — Yen Vector
- mql5.com/en/blogs/post/786022 (2026-12-23). Text (not openable in headless browser).
- M30: buy/sell stop at the high/low of the previous two sessions; only when short ATR > long ATR; RSI and pattern filters; fixed SL/TP; breakeven; flat before rollover. Parameters NOT published.
- Claimed tester 2010-2026 (no commission): 482 trades (~2.4/month), 54% win, PF 1.91. Far too rare for the pip goal.
## M25 René Balke — time-range breakout
- TSB write-up of his video (youtube.com/watch?v=-_Ctg8JXaIQ): traderssecondbrain.com/strategies/gold-time-range-breakout. Text.
- GOLD version: range 03:05-06:05; first 5-min close beyond; max 1 buy + 1 sell; stop 1% of price; flat in the evening. Page conflicts on target (10R vs none) and cut-off time. His USDJPY video youtube.com/watch?v=jh0EOTFGR0k (6,297 views) not opened; USDJPY settings not found.
- TSB replay: gold +, platinum -.
## M26 BacktestingMax — plain London breakout of Asian range
- backtestingmax.com/backtests/london-breakout. Text. 2020-25, 8 pairs + gold. Candle-close entry lost in 13 of 18 tests; USDJPY and EURJPY were the ones positive on 5m and 15m in both sub-periods (USDJPY 5m +43%). Stop-order version about break-even after half-spread. Range times/stop/target not captured. Vendor's own engine.
