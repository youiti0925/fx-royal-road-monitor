# v3_count PREREG(結果の前に固定)— 実験 / EXPERIMENT。study_gate 不合格。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。

前の回で分かった負けの原因:入るのが遅い(線から 13〜30 pips 先)、損切りが遠い(足が違う。まん中 41、最大 290 pips)、利確の場所が間違い、戻しの端が半分の場面でずれていた、下げているのに「上」と読んで買っていた、45 項目のうち絵と合うのが 5 個だけ(item_check)。
今回それを直すために変える所:v3(入る値段は線の帯の中、損切りは線と戻りの端の外で 5 分足、利確は抜けた後の直近の高値・安値、向きは人が引く大きい波、日足/4 時間足に逆らう時・急な動き・指標の前後は入らない)。加えて G1(下)。合図・絞り・降り方のどれか 1 つだけを変える回ではなく、原因になった作りを全部直した後の最初の数え。

前のどの回と似ているか:signal_rebuild の S2(抜けて戻って入る)、line_entry(線で待つ)。違い:あの 2 回は入る値段が線から遠い/損切りが型の端で 36〜63 pips/向きと戻しの端が古い作りだった。今回は絵で 7 枚(見本 1・4・6・8・9・10・13)を設計役が開き、入る値段 0.4〜2.8 pips、損切り 4.8〜14.1 pips で線の外、利確は損切りの 2.0〜9.3 倍、伸びた後の入りなし、を確かめた。型に見えるかは 4 枚が「はい」、3 枚(6・8・9)が弱い → G1 で直す。

Scope: USDJPY, development only 2022-02-11..2024-01-31. Nothing later is opened. Year 1 = ..2023-01-31, year 2 = 2023-02-01... BOTH YEARS HAVE BEEN USED MANY TIMES; this is not a clean test.

Build fix before counting (definition error seen on samples 8, 9; not tuned on outcomes):
 G1 "first break only": a flip line counts only if, between the bar that confirmed the swing and the break bar, no M5 bar closed beyond the line in the break direction; and the return + sign must come within 24 hours of the break (already in v3) with no M5 close back beyond the zone (already in v3).
Entries = research_pdca/v3 code with G1, list rebuilt once. Groups: BIG flip, BIG pattern, SMALL flip, SMALL pattern. Same event in BIG and SMALL is counted once in "ALL".

Fills: entry = first minute at/after the next M5 open; buy at ask, sell at bid; ask = max(ask, bid + 0.004); cost 0.5 pip per trade.
 Stop/target on 1-minute first touch (buy exits on bid, sell on ask); same minute = stop; stop fill = worse of the stop and that minute's open.
 Time limit 3 trading days (exit at the last close before it). Trades whose window meets the known minute-data hole 2023-06-30 20:59..07-09 21:16 UTC are skipped and counted as skipped.

Exits (all three reported side by side; nothing chosen after seeing results):
 XA (materials K56/K57): stored stop, stored target 1.
 XB (AI の仮定, for the 70% win-rate goal): stored stop; target = entry + 1.0 x stop distance.
 XC (AI の仮定): half at +1.0 x stop distance, then stop to entry for the rest; rest at target 1.
Main result for "money" = XA on ALL. Main result for "win rate" = XB on ALL. A win = net pips > 0 after cost.

Report per group x exit x year: trades, wins, losses, win rate, net pips, yen (10,000 units: 1 pip = 100 yen), average win / loss, net without the best 5 trades, median and max stop pips, trades per week vs targets (BIG ≈ 1 a week, SMALL several a day).
Random baseline (ALL, XA and XB): same side, same stop and target distances, entry at a random M5 open of the same UTC date; 1,000 draws; p = (1 + draws with net >= real) / 1001, per year.
Conditions as facts, not gates (owner: 条件は確率を上げる要素): for each recorded fact at entry (K36 line held >= 2 times before the break, K28 break ok, K41 named reversal candle on the sign bar, K42 confirmation candle, K31 depth 38.2–61.8 / < 38.2, K09 zone reached, K10 wall within 3 H1 ATR ahead, K13 state per timeframe, K45 indicator with/against, K47 count, K49 count, K50 count, dir_owner same/opposite, weekly warm-up same/opposite, session Tokyo/London/NY, RR band) → trades, win rate, net for "with" and "without" (XA and XB). Reported as observations only; no rule is picked from them in this round.
Also reported for comparison only: the entries dropped by K08, by RR < 2 and by G1, scored the same way (to see whether those rules help).
Pass line (stated before results): money — XA net > 0 in BOTH years AND net without the best 5 > 0 AND p <= 0.10 in both years; win rate — XB >= 70% in both years with net > 0. If the trade count of ALL is under 100 the result is "回数不足" whatever the numbers.
Cut-off check: 20 trades recomputed with later minutes removed (entry facts rebuilt; exit by a separate plain loop) must be identical.
No confirmation run here. Every later window has already been used 2–3 times; a confirmation needs a separate pre-registration.
If the result is bad: open the losing trades' pictures first, state the cause, fix that cause (CLAUDE.md 0b). No rule is added the same day from the numbers alone.
