# Other traders' rules: plan (written before any outcome was computed)

**EXPERIMENT on other people's rules. A separate method from the owner's royal road; do not mix. `study_gate.py` not
passed, pictures not approved.** USDJPY, entries 2022-02-11..2024-01-31 (y1 to 2023-01-31, y2 from 2023-02-01), data
< 2024-02-01 (`own.load()`). Development years, already used. Pages re-fetched 2026-12-27 through a summarising tool
(quotes below are as that tool returned them). "A:" = my assumption.

## Common
- Bid/ask from the 1m data, ask floor bid+0.4 pip; stop first in a shared minute; stop gap fills at the minute open.
  Extra cost +0.0 / +0.5 (main) / +1.0 pip. Open at data end: closed at the last price.
- M15+ signals (T1, T5): fill at first 1m open >= signal minute end + 1 min. M1 signals (T2-T4): next 1m open.
- Frames, direction rule = clean_v2 (`own.direction`, H4/D New York 17:00, Friday-17:00 bar dropped). State = last closed bar.
- Sells are the exact mirror of buys. Indicators use bid closes (A).

## T1 ramenKing / Baccarat-mura (T1a H1 SMA200, T1b H4 SMA200, T1c H1 EMA200)
Sources: 「1時間足の200SMAを目安にしました」「デイトレードでは順張りしますが、エントリーは押し目買いや戻り売りが基本」
(ramenKing, ZAi 433417); 「ドル円は日足で上がっているので、4時間足でサポートになるところで買えばいい」(Baccarat-mura).
Neither page gives a stop or target; those below are the task's, not the traders'.
- Daily state up (A: `own.direction` on D stands for "daily trend up").
- A: line = average at the last closed frame bar. A: "above" = the whole bar (low) above its average. Entry = first 1m low
  at/below the line after >= 20 such closed bars in a row; a touched bar breaks the row.
- Stop: A: most recent confirmed (5/5) frame swing low below the signal minute close, minus (spread + 1 pip).
- Target: A: "previous high" = highest frame high during the run above the line (to the touch).
- A: fill at/beyond stop or target: no trade. Overlapping trades allowed.

## T2 Busena counter-trend (busenablog.com/fx-scalping)
Source: 「時間軸は、1分足です。」; 20 EMA; envelopes 0.1/0.15/0.2/0.25/0.3/0.4%; zone① about 2 pips, ② 3, ③ 4, one pip more
further out; 「利食い損切り幅は、常に1対1にしておきます。」; 「ヒゲが出現した瞬間に「買い」で入ります。」
- A (task mapping; the page's zone table is an image): 4 lines 0.1/0.2/0.3/0.4% with stop = target = 2/3/4/4 pips.
- A: line = EMA of the previous closed 1m bar x (1 -/+ pct). Signal: low below the line and close back above it; zone = the
  deepest line pierced. Fill next minute open. A: the "2 ticks / second reversal" for outer zones is not coded.
- A: one position at a time; after a trade in zone k, no new trade on that side in zone <= k until a bar touches the EMA
  (from 「同じゾーンでトレードを繰り返していると、連敗する可能性がある」).
- News skip: SKIPPED (the repo calendar files start 2024-03). Not coded: speeches, key-level breaks, August/late December.
  No pair or hours given by the source.

## T3 Busena with-trend (busenablog.com/trade-skills20250404)
Source: 「移動平均線より下でショートする」「1分足の戻りがあれば順張りのショートをする」「それを上抜けしたところで損切りできる」
「ゾーン①かゾーン②に到達した10pips前後」.
- Short when H1 state down (A: meaning of 順張り direction) and the previous 5 closed 1m bars all closed below the EMA (A),
  previous bar's high below its EMA (A: fresh pullback), this bar's high >= the EMA (previous value) and close below it.
- Fill next open. Stop: first 1m close above the EMA, out at the following open. No hard stop. Target: fixed 10 pips.
- A: one position at a time.

## T4 Jun: fade the overshoot (forex-online.jp vol2, vol13)
Source: 「レートが行き過ぎた局面「オーバーシュート」を見極めて、そこで逆張りを仕掛ければ」「僕の損切りラインは20pips。」; no fixed
target. The page says entry is judgment; everything about the trigger is A.
- A: level = confirmed (5/5) H1 swing low that no 1m low has crossed between its confirmation and the 5-minute window.
- A (buy): within bars t-4..t the low goes below the level, the close before the window is above it, fall from the highest
  high (window, up to the low) to that low >= X pips (X = 15, also 25), bar t closes back above the level. One trade per level.
- Fill next open. Stop 20 pips from fill. Target: A: origin = that highest high. One position at a time.
- A: hours JST 09:00-11:00, 16:00-19:00, 22:30-01:00 (his hours from the task/report); also reported without the filter.

## T5 round-number take profit (report idea 8, Osler) on clean_v2 entries
- Buys: next 00/50 level above fill (A: if level - 2 pips <= fill, the following one); if level - 2 pips < the leg's chart
  target, take profit there. Exits X2 and X1. Only the change is reported.

## Comparisons and flags
- Random (T1-T4): same side, same year, same JST hour, same daily state (T3: same H1 state and price on the same side of the
  EMA), same stop/target distances and exit mechanics; 1000 draws per entry; mean, 95th, p = share >= real.
- Symmetric reading (T1, T4): stop = target = the entry's own stop distance, win % vs the same random. T2 is 1:1 already.
- T1, T4: median best/worst move within 4h and 24h, entries vs random.
- Break-even win % = mean loss / (mean win + mean loss) of that cell at that cost.
- Cells: T1a, T1b, T1c, T2, T3, T4x15, T4x25, T4x15-allhours, T4x25-allhours = 9, x 2 years. T5: 2 change cells.
  FLAG only if at +0.5 total > 0 AND above the random mean in BOTH years (also state whether above the 95th).
  With no edge at most about 1/4 of 9 = 2.3 cells would be above the random mean twice (fewer also positive).
- "Least bad" (for cards if nothing flags): highest minimum over the two years of pips per trade at +0.5, cells with >= 10
  trades in each year. Cards: 6, seed 90, before-entry picture only. No tuning after results.
