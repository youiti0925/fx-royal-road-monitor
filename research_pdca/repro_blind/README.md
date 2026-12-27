# Blind rebuild of confirm_2024/PREREG.md (reproducibility test)

Replication check only. Not a performance result: scripts/study_gate.py was not passed (nor for the original),
entry charts have no owner approval. Run: `python3 code/blind.py`. Trade list: `tables/trades_blind.csv`.
Read before the tables: CLAUDE.md, docs/LESSONS.md, confirm_2024/PREREG.md. No other study file.

## Written BEFORE opening any reference output: "the rule does not say…" (choice taken)
1. "same as zone_year2/check/own.py": the text defers to code, which this test may not read.
2. Pivot ties: strictly above/below all 5 bars each side?  (strict)
3. Direction: up uses the "latest confirmed high", down uses the "low before the running high". How does down turn up again?
   (literal: latest confirmed high). Mirrored "high before the running low" is the other reading.
4. First direction from no state (close beyond latest confirmed high / low). "Running high" = highest high since the turn.
5. Is "sell = mirror" also applied to the direction definition? (one state machine, used for both sides)
6. "Since direction turned": which frame, includes the turning bar? (wave frame, includes it)
7. Pivot confirmation time (at close of the 5th bar to the right).
8. H4/D bar boundaries: NY 17:00 with DST, H4 = 17,21,01…; bars known only at their nominal end.
9. Forming wave bar "made from M15": closed M15 bars of the open bucket (chosen).
10. "Start = latest confirmed low" in the forming case: latest pivot low regardless of position (chosen).
11. "Low before T" / "high from that low": pivot bar index < T's bar; end = max from that pivot bar.
12. "After the high": after the M15 bar that made the high; "first" bar is counted once per end high, even if
    start/end later change. A first touch in the past (e.g. while direction was off) = no visit.
13. Do wave lines update during a visit (new pivot, direction flip)? (frozen at the touch bar)
14. Does a direction flip end a visit? (no: only new high or 78.6 close). New high = M15 high > end.
15. Can the touch bar itself be the signal? (no)
16. Direction must be right at the signal bar only; a failing bar is skipped (chosen). Previous close = previous M15 bar.
17. After a signal that fails "C > L, end > C": visit used up (stated). No signal expiry otherwise.
18. "Overlapping visits": time overlap from touch to visit end, per side; earliest signal wins, tie -> H4.
    Or: overlap of open trades? Or one trade per same high? Same-frame simultaneous trades are allowed.
19. ATR14 Wilder seeded by the mean of the first 14 TRs, bid M15.
20. "Next 1-minute bar": first M1 stamped at/after the M15 close. Delay = first M1 at/after close+1 min.
21. Delayed entry already beyond stop/target: enter and exit at that open.
22. Gap: open beyond stop or target fills at the open; stop checked first. Exit can be in the entry bar.
23. Period boundaries are UTC or NY dates? (UTC). Data starts 2022-01-02; warm-up length not stated.
24. P1/P2 outcomes may use later data (up to 2025-06-30).

## Blind result
| period | trades | main: wins, pips | raw: wins, pips |
|---|---|---|---|
| 2022-02-11..2023-01-31 | 64 | 60, +722.7 | 61, +795.9 |
| 2023-02-01..2024-01-31 | 83 | 72, +544.9 | 76, +635.0 |
| 2024-02-01..2025-06-30 | 85 | 67, +101.9 | 69, +63.8 |

## Comparison (opened after the above was written)
Opened: confirm_2024/README.md, confirm_2024/tables/trades.csv (row=main), zone_year2/tables/trades_y1,y2.csv
(row "E2 push s786", exit fixed, cost 0.4), summary_y1.csv. No study code. Match = same side, within 15 min.

Blind: matched 172/209 (82%); 60 extra (172 of my 232 = 74%).
P1 51/56, extra 13. P2 63/78, extra 20. P3 58/75, extra 27. P3 main +101.9 (ref +544).

Readings added one on the other (found by fitting to the reference; NOT blind):
| step | matched | extra | P1 raw | P2 raw | P3 main |
|---|---|---|---|---|---|
| blind | 172 | 60 | +796 | +635 | +102 |
| direction mirrored (down->up = close above confirmed high before running low) [item 3] | 188 | 3 | +866 | +760 | +265 |
| + pivot ties count (>=, <=) [item 2] | 191 | 4 | +875 | +770 | +265 |
| + changed wave = new visit; first touch counted only from when the wave is known [12, 13] | 207 | 5 | +868 | +811 | +366 |
| + same-bar H1/H4 tie -> H1; minimum spread 0.4 pip [18, unstated] | 207 | 6 | +875 | +902 | +466 |
| + a wave that comes back after another one is new again [12] | 209 | 6 | +875 | +902 | +512 |
| reference | 209 | 0 | +815 | +897 | +544 |
In the last step all 209 matched trades equal the reference pips; P3 matched main +544.2 = reference,
P3 stop/target equal 75/75. The 6 extras (P1 3, P2 1, P3 2) are NOT explained; probably the overlap rule [18].

Run: blind.py -> compare.py; variants.py "rep_last:dir_mode=mirror,once_per_high=False,lookback=False,strict_pivot=False,tie=H1,min_spread=0.4,replace=True,memory=last"
(the output is saved as tables/trades_fitted_after_compare.csv).
Outcomes of several readings on 2024-02..2025-06 were computed during diagnosis: do not pick a rule from them.

## Sentences to add to PREREG.md (to reproduce the reference)
1. 山は左右 5 本の高値以上(同じ値を含む)、谷は安値以下。5 本目の足が閉じた時に確定する。
2. 向きは 1 つの状態で持つ。上の時に下へ変わるのは、走っている高値より前の確定した谷を終値で割った時。下の時に上へ変わるのは、走っている安値より前の確定した山を終値で越えた時。まだ向きがない時は、直近の確定した山(谷)を終値で越えた(割った)方にする。
3. 波の始まりか終わりが変わったら別の波とし、前の訪れは打ち切る。前に出た値の波に戻った時も新しい波とする。
4. 最初の触れは、その波が分かった足から後だけを数え、前の足はさかのぼらない。
5. 同じ足で 4 時間足と 1 時間足の両方に合図が出たら、1 時間足を採る。
6. 売値と買値の差は、最低 0.4 pips とする。
7. (6 件の余分を消すための重なりの決まりは、文にできていない。「訪れがどこからどこまでなら重なりか」を own.py を読んで書き足す必要がある。)
