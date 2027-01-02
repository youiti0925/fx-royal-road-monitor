# SOURCES run_cut
Read: CLAUDE.md, docs/LESSONS.md (7-9); owner_decisions.md (M316-M344 section; Q6/M164 rows); CORE.csv K13, K14, K53, K59; entry3 (README, PREREG, SOURCES, ASSUMPTIONS, code, rows/trades tables);
wave_marks/code/marks.py; code of line_turn (lt.py), line_shape (ls.py), line_shape2, line_shape_small; scene4 core.put.
Not read: the slides, reference images, LEDGER and owner_messages.txt in full.

## Basis (quotes)
- K14: "A trend continues until the last pullback low (or last rally high) is broken by a candle body close; a wick alone is not a break." 「ラスト押し安値 / 構造崩壊 / 押し安値(LHL)/戻り高値(LLH)を実体で割らない限り現トレンド継続 / ヒゲのみの抜けは崩れと見なさない。」
- K53: stop 「根拠が完全に崩れる位置」, 「右肩の山(または谷)の少し外側」.
- Owner M344: 「自分が信じてる方向に伸びる分にはいいよ、逆にいったら引かないとだめだろ」. Owner Q6/M164: ATR x 0.5 outside.

## CORE rows in full (requirement / quote)
- K13: Market structure is classified by Dow theory from confirmed swing highs and lows (HH, HL, LH, LL) into uptrend, downtrend or range on each timeframe, and the swings used are drawn.
  quote: 3. ダウ理論で相場構造を見る / 上昇トレンド / レンジ / 上昇=HH(高値更新)とHL(押し安値切り上げ)の連続。下降=LH(戻り高値切り下げ)とLL(安値更新)の連続。
- K14: A trend continues until the last pullback low (or last rally high) is broken by a candle body close; a wick alone is not a break.
  quote: ラスト押し安値 / 構造崩壊 / 押し安値(LHL)/戻り高値(LLH)を実体で割らない限り現トレンド継続 / ヒゲのみの抜けは崩れと見なさない。
- K53: The stop sits where the reason for the trade breaks, according to the entry method: beyond the last pullback low/rally high (Dow), beyond the right shoulder (head-and-shoulders), at least ATR x0.5 beyond the trendline, beyond the body break of the horizontal line, beyond a body break of 78.6% (Fibonacci).
  quote: 根拠崩壊ライン / 構造ベースstop / 損切りは『自分の想定した相場の根拠が完全に崩れる位置』に置く。 / "entry_method": "三尊/逆三尊ベース", "stop_placement": "右肩の山(または谷)の少し外側" / "stop_placement": "ラインの明確な外側 (ATR×0.5以上の距離)" / "stop_placement": "78.6% を実体で抜けた外側 (それ以上戻すとトレンド失効)"
- K59: After results, every trade is reviewed with the owner questions: what was aligned on wins, what was missing on losses, conditions under which it should not have entered, stop position bad?, entry position bad?, against the higher timeframe?, against fundamentals?, no line or reason?
  quote: 10. トレード後に検証する / 勝った時に何が揃っていたか / 負けた時に何が欠けていたか / 上位足に逆らっていたのか / ラインや根拠がなかったのか
