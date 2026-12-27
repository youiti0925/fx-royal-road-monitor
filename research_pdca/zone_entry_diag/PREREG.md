# PREREG zone_entry_diag (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any flag count, split or picture. Already known: zone_shape / zone_shape2 (59 trades +854, median -5); the candidate failed a later-period check (not opened here).
Run once. Closed list. USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 1 = to 2023-01-31, year 2 = from 2023-02-01.

## Trades
zone_shape code unchanged: R3x, M5 shapes, E2a and E2, all-depth (0..78.6) one-open-per-wave list, RC+N exit, costs as there. Zone = 50..61.8 of that list. Must reproduce E2a zone 59 / +854 and E2 zone 28 / +796, else stop.
Flags and splits only LABEL existing trades. No trade is removed from the one-open rule, so no new trade appears.
Symbols: s = +1 buy / -1 sell; i1, i2 = first/second point M5 bar; t = signal bar (entry = next minute open); N = neckline; A(x) = ATR14 of M5 at bar x.
Wave = start S (H4 bar q), end E = extreme M5 price from the start of H4 bar q up to but not incl. i2 (wave_pick2 part3.group), e = its M5 bar.

## Part 1 flags
- d1 (AI ASSUMPTION, spike wave): H4 bars from q to the bar holding e. Each bar's share = how much it pushes the running extreme (from S) further toward E, using M5 bars up to e. Shares add to |E-S|.
  d1 = the two largest shares are together > 50% of |E-S|. A wave of 1-2 H4 bars is therefore always d1.
- d2 (AI ASSUMPTION except 61.8 = K31): d2 = d2a or d2b.
  d2a: M5 bars e+1 .. i1-1 (pullback before the first point): the deepest price is beyond 61.8% of the wave. No such bars (e >= i1-1): false, counted.
  d2b: the second point is not the deepest of the pullback so far: with D = lowest low (buy) / highest high (sell) of M5 bars e+1 .. t, s*(p2 - D) > 0.5*A(i2).
- Report zone trades (E2a, E2): all / d1 / not d1 / d2 / not d2 / d2a / d2b / neither: trades, W, L, win rate, net pips, yen (10,000 units), year 1, year 2, median, avg win, avg loss.

## Part 2
Groups: E2a zone, E2a all-depth, E2 zone, E2 all-depth.
(a) M5 bars from the entry bar to the exit (exit bar - entry bar): bins 0-1, 2-3, 4-6, 7-12, 13-48, 49+; median.
(b) max favourable move (zone_shape2 Lab.mfe: best bid/ask while open, minus 0.5): bins <=0, 0-5, 5-10, 10-20, 20-50, >50; median.
(c) any M5 close back beyond N (s*(c-N)<0) within bars t+1..t+3, t+1..t+6, t+1..t+12: yes/no count and net. Note: the same event is the neck exit, so this describes the exit; it is not a finding.
Fast loser = net <= 0 and (a) <= 12. Runner = net >= +20 pips. Other = rest.
Splits (each yes/no; "after entry" = not known when entering at E2a time):
S1 break margin: s*(c[br]-N) > 0.3*A(br); br = t (E2a), t-1 (E2). E2 is all yes by definition.
S2 next bar went further: s*(c[br+1]-c[br]) > 0 (after entry for E2a; E2 all yes).
S3 K28 both = S1 and S2 (after entry for E2a).
S4 break bar body s*(c[br]-o[br]) >= 1.0*A(br) (doctrine "confirmation_candle").
S5 neckline distance |N - p2| >= 3*A(i2) (AI ASSUMPTION for the cut; the swing detector already needs 2 ATR).
S6 reversal candle at the second point: src/fx_monitor/structure/candles.py is_pin or is_engulf, pip 0.01, on bar i2 or i2+1 (the two-bar window is an AI ASSUMPTION).
S7 retest held (K43; after entry; reading of "depth" is an AI ASSUMPTION): a = A(t). Window t+1..t+12, ends at the first close back beyond N. Return bar r = first bar with low <= N+0.3a (buy) and R - low >= 0.3a, R = highest high of bars t..r-1.
    Held = a bar j >= r in the window closes beyond R, and R - (lowest low of r..j) <= 1.0a. Sell mirrored.
S8 d1. S9 d2.
Per split x group: yes and no, each year 1 / year 2 / both: trades, fast losers, runners, net pips.
p (both years, uncorrected): split labels shuffled inside each year, 10,000 draws, seed 123, two-sided, for (i) fast-loser share yes minus no and (ii) mean pips yes minus no. A constant split has no p.
"Separates fast losers in both years" = share difference has the same sign and is >= 15 points in year 1 and year 2, and p(i) < 0.05. Otherwise "does not". Observations for a designer only; no rule, no best pick.

## Part 3 pictures
E2a zone list, entry-time order. Fast losers and runners separately: n in group, N = floor(n/6), trades 1, 1+N, .., 1+5N. One panel each: M5 from 36 bars before the first point to 36 bars after the entry bar; points, N, entry, first 12 bars from entry shaded. 3 rows x 2 columns per sheet, 2400 px wide. docs/research/round145/losers.png, runners.png.

## Cut-off check
20 random trades (seed 123) of the two all-depth lists: shape, wave, pct, d1, d2a, d2b, S1, S4, S5, S6 rebuilt from M5 bars cut at t and H4 cut at its close time; S2/S3 from bars cut at br+1, S7 from bars cut at t+12; exit re-run with data after the exit removed. Identical.
