# PREREG line_turn (実験 / experiment; study gate not passed, not the royal-road verification, nothing owner-approved)
Written before any band or LT result was computed or drawn. Nothing below is adjusted after results. No search over numbers.
Question: ZT had no waiting place for 49 of 107 big moves. What if the place is the owner-checked horizontal lines of watch_lines, and everything else stays as ZT?
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 2 = from 2023-02-01. "AI" below = AI assumption (ASSUMPTIONS.csv).

## Bands
1. Lines = watch_lines L1 + L2, its own code (code/lines.py), same known-at-the-time rule, same life (born .. second break).
2. Link (AI): two lines are linked if their prices differ by <= 0.5 x ATR14(H4) of the last H4 bar closed before the later line became usable. The link never changes.
3. Band (AI) = linked group (chains included) among the lines alive at that moment; lowest to highest member price. A band lives while any member lives. A one-line band has height 0.
4. Role (AI): a new band is support if the last H4 close is above it, resistance if below, else the oldest member's watch_lines role. After that only K28 changes it: an H4 close beyond the far edge by 0.3 ATR and the next close still beyond. A group with old members keeps the role of its oldest member that has one.
5. State at a moment uses only H4 bars already closed.

## Rule LT (long = support band; short = exact mirror)
1. Arrival: an M15 bar with low <= top + 0.25 A and high >= bottom - 0.25 A, on a band that is not used. A = H4 ATR14 of the last closed H4 bar at arrival, kept for the trade. (0.25 borrowed from ZT, AI.)
2. Turn: first M15 bar AFTER the arrival bar with close above the last known M15 swing high (marks B). Enter at the next M15 open.
3. An arrival is dropped (AI) if, before the turn, a whole M15 bar is >= 1 ATR away from the band, or the band's role flips.
4. One trade per arrival. The band (all its lines) can be used again only after a whole M15 bar is >= 1 ATR (current) away from it (AI).
5. Stop: lowest M15 low from arrival bar through signal bar, minus 0.1 A. Touch stop on minute data, fills as zt.py (ask/bid, ask >= bid + 0.4 pips, gap fills at the open, plus 0.5 pips per trade).
6. Exits, same entries:
   - LT-hold: stop, or H4 body close through the H4 swing low (marks B), exit next open. The line = last known H4 low, only moving up. A low that price is already below (at entry or when first seen with no line yet) is not used until price has closed above it (AI; ZT started from its zone bottom which was always below).
   - LT-tp: also a limit at the near edge of the nearest band ahead whose near edge is >= 1 A from the entry price (bands as known at entry, any role; 1 ATR is AI). No such band: same as LT-hold. Same minute: stop before target.
7. Trades may overlap, also from neighbouring bands on the same bar (as ZT; not de-duplicated).
## Variants (all shown)
LT-all (every signal); LT-with (only if H4 state by marks B = trade direction; state none = no trade); LT-noagainst (skip only if state = opposite). State = last closed H4 bar at the signal. Filters drop trades; they do not change which bands are used. x exits hold / tp = 6.

## Before counting
ZT-hold must give +308 / -235 and X0 H4 +767 / +317, else stop.
## Counting
6 LT variants x (year1, year2, both) x (all, buy, sell) = 54 cells; X0, PB1, ZT-hold, ZT-tp the same way = 36 more.
trades, wins (pips>0), losses, win rate, pips, yen (10,000 units, 1 pip = 100 yen), average win/loss, trades per week (owner target for big waves about 1),
median stop pips, pips without the 5 largest trades, random baseline 1,000 draws (same side and holding time in M15 bars, random start in the year; mean, 95th pct, p = share >= rule), seed 122.
Big legs: the 107 of zone_turn_diag; a leg is ridden if a trade in its direction is open during it (as diag). Also the same count for random-start copies (1,000 draws), because more trades touch more legs.
Cut-off check: 20 random LT entries (seed 122) recomputed with all data after the entry time removed; must be identical.
## Pictures
10 H4 strips with bands, every LT-all entry coloured by LT-hold result, stop and target lines. M15 close-ups: first trade entered in strips 1,3,5,7,9 and the 3 lowest LT-hold pips (next ones if already picked).
