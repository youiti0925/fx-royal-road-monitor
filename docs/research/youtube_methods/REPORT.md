# YouTube / trader-method research (2026-12-27)

## Bottom line
- 36 rule sets recorded (M01-M36, about 25 authors). Few are complete; none shows a verified live record.
- **No YouTube video was opened or watched.** Watch pages returned HTTP 429 + "I am not a robot". Search result pages loaded. Rules come from written pages.
- Nothing found supports ~1,100 pips/month. The fully specified breakouts trade at most 1-2 times a day; the high-frequency scalps leave the key part to judgment.

## (a) 12 most codeable methods that differ from what we tested
Ranked by completeness of rules. Trades/day is my estimate (per pair) unless marked.

| # | Method | What must still be chosen | Trades/day | Evidence shown |
|---|---|---|---|---|
|1| M20 Tokyo range, 15m close break in London, stop other side, exit London close | nothing major | 0-1 | none |
|2| M22 Tokyo (or 1st London hour) box break, stop = 1 width, target 1-2 widths | box choice | 0-2 | 2 months, not USDJPY, mixed |
|3| M16 9:00-11:30 box, break from 15:00, SL20 / TP30-50 | exact TP | 0-1 | claim only |
|4| M21 9:54 JST candle break, stop Tokyo high/low, 1.5R | "clean break" | 0-1 | none |
|5| M10 Bollinger +1σ entry, stop middle, target 2σ | TF, period | 5-15 (1m) | none |
|6| M18 London 17:00 momentum, swing stop, 1ATR trail | momentum, swing | ~0.4 (claimed count) | seller's backtest PF 1.58 |
|7| M28 NY 10-11 sweep + first FVG, 2R | sweep detail | 0-2 | 3rd-party: + on US indices only |
|8| M33 USDJPY FVG return, 50EMA, volume, 2R | FX tick volume | 0-4 | none valid |
|9| M27 first FVG in 3 NY windows | liquidity target | 0-3 | 3rd-party: loses |
|10| M12 Bollinger squeeze then follow expansion | squeeze width, stop | 1-6 (5m) | none |
|11| M02 follow the break of an old daily low/high (1m) | level choice, stop, target | 0-3 | anecdote |
|12| M04 Tokyo re-buy of previous consolidation, +5 / -10 sen | consolidation definition, direction | 10+ | anecdote (2013) |

## (b) Ideas shared by independent traders — test these first
1. **Quiet range, then break at London** (M16, M20-M23, M25, M26): Tokyo box, one trade a day, stop at the other side or one width, exit by session end. Most agreement, easiest to code. M26 says USDJPY was one of two pairs where it was positive. Low frequency.
2. **Follow the break of an obvious high/low where stops sit** (M02, M03, M05, M09). The opposite of our "fade the stop run" test. M29/M32 take the reverse side, so test both on the same levels.
3. **Fixed time windows** (London 8:00, NY 10-11, Tokyo open) decide WHEN; direction is secondary (M18, M27, M28, M33).
4. **Squeeze then expansion** (M12, M10, M24's ATR filter).
5. **Scalpers' exits**: cut at once, take small, direction from the day's one-way move (M03, M04). Needs tick-level data and spread; 1-2 pip targets are very cost-sensitive.
- Also common but already tested: higher-timeframe direction then pullback entry.

Frequency note: to trade often with these, one would run several windows and pairs together. That is my suggestion, not any source's rule.

## (c) Could not be opened, and why
- YouTube watch pages: 429 + reCAPTCHA (first curl request and headless browser). Not bypassed, no further watch requests. So no descriptions, chapters, captions, playback or video screenshots.
- One YouTube search query returned no data.
- note.com/jux article: paywall. ruifxblog.com: "verifying your request" page.
- mql5 blog pages: 404 in headless browser (text read through the fetch tool).
- Bob Volman and Kathy Lien rules: in books; only unofficial copies turned up, not opened.
- A Google Doc silver-bullet checklist: redirect, not followed.
- No concrete rules found for 及川圭哉, FXゴールドナビ, ななせまる, 柴犬FX, よすが, 検証さん, しん, BNF, 今井雅人.

## (d) Sources by how they were accessed
- **Video watched / video screenshots: none.**
- **Page text AND chart images looked at** (shots/): gentosha ぶせな; zai ジュン (464457, 499068), 羊飼い (144924), バカラ村 (132430); note 猫とFX; regimag (FX手法検証チャンネル); fx-winwin.
- **Page text only** (through a fetch tool that returns a condensed reading, so check exact wording before coding): fx-works; gentosha 42252; note 松沢美沙, 悪魔工房 (free part); tasfx; TradingView (yuzu_fx, humayunmha, Stockhock, Spencer1976); mql5 (Libetti, Shakya); traderssecondbrain pages; fxreplay; fxverseinsights; backtestingmax; xn--fx-xt3c.jp (samurai-scal sales page: indicators are locked, no rules).
- **Search snippets only**: M07 ぽん太; all videos in videos/05_youtube_search_leads.md.
- Screenshots are from third-party pages, kept for private study; do not republish.
- Read none of the owner's materials for this task.
