# small_final PREREG(結果の前に固定)— 実験 / EXPERIMENT。study_gate 不合格。王道の検証ではない。観測専用 / 売買未使用。
Scope: development only. Nothing after 2024-01-31 is opened or computed. USDJPY.
Data: year 1 = 2022-02-11..2023-01-31 (choose), year 2 = 2023-02-01..2024-01-31 (check). BOTH YEARS HAVE BEEN USED MANY TIMES BEFORE; year 2 is not a clean test.

Scenes: research_pdca/broad_scenes/tables/scenes_SMALL.csv (H1 direction, M15 trigger), unchanged.
Fills (as broad_outcome/code/run.py): first minute at/after the trigger bar end (= next M5 open); buy at ask, sell at bid; ask = max(ask, bid+0.004);
cost 0.5 pip per trade; stop/target on 1-minute first touch; same minute = stop; stop fill = worse of stop and that minute's open;
time limit 3 trading days (exit at last close before it); trades whose window meets 2023-06-30 20:59 .. 07-09 21:16 UTC are skipped.

Entry sets (no other filters):
 E0 all scenes.
 E1 K07_h4_dir == same AND K53_beyond_786 == no (unknown = no entry).
 E2 E1 AND all 10 helper facts "with": H1 and H4 x {SMA20, SMA75, MACD sign, MACD slope, MACD histogram slope} (the group 助け of broad_outcome; RSI is not in that group).
 E3 E2 AND K03_us_event_60min == no AND range24h_ge_2_daily_atr == no (unknown = no entry).

Exits:
 X3 half at target 1, stop to entry, half at target 2 (broad_outcome; scenes without a valid target are left out).
 XT no target. Initial stop = stored stop. M15 swing low (buy) = a bar whose low is below the 5 bars before and not above the 5 bars after (dow.pivots, bid bars);
    it is known at the end of the 5th bar after. For every such low that becomes known after the entry time: if low > current stop and low - 0.1*A > current stop,
    stop = low - 0.1*A, from the next minute. A = H1 ATR14 at the entry decision (atr_dir_pips/100). Sell = mirror with swing highs. Same time limit.
 XM XT, and once: at the close of the 8th M15 bar starting at/after entry, if (close - entry) in the trade direction < 0.5 x (entry - initial stop), exit at that close
    (close of the last minute of that bar, bid for buy, ask for sell).

Report: 12 combinations x year. Choice rule (fixed): highest year-1 net pips AMONG combinations whose year-1 net without the best 5 trades is > 0;
if none, "none". Year 2 of the chosen one is only shown, not used. No second pick, no tuning after seeing year 2.
Random-entry baseline (chosen combination): same side, same stop/target distances and same A, entry at a random M15 bar start of the same UTC date;
1,000 draws; p = (1 + draws with net >= real)/1001, per year.
Cut-off check: 30 random trades of the chosen combination recomputed with later minutes removed (scene facts rebuilt; exit by a separate plain loop).
Confirmation: NOT run here. See CONFIRM_PREREG.md if a combination is chosen.
