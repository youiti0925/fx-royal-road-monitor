# SOURCES: where to ENTER on a pullback (verbatim)
## research_pdca/materials/CORE.csv (quote column)
- K08: 「上位足が上昇トレンド → 下位足では『買い』のみを狙う」 -> PB2
- K09: 「上位足のフィボゾーン到達 → 下位足にズームしてダブルトップ等のネック割れを発火点に使う」 (not implemented)
- K13: 「上昇=HH(高値更新)とHL(押し安値切り上げ)の連続。」 -> PB1
- K14: 「押し安値(LHL)/戻り高値(LLH)を実体で割らない限り現トレンド継続」 -> exit
- K24: 「ぴったり反転は稀。ゾーン到達 + ローソク足の反転兆し確認後にエントリー(線へのピンポイント執着禁止)。」 -> wait for the turn; here the "turn" is only the 2 x ATR swing confirmation
- K36: 「3ステップ: ①天井に2度抑えられる ②天井を力強く突破 ③かつての天井が床に変わる。」 -> PB3 (the "held twice" and "strongly" parts are not implemented)
- K40: 「上位足の根拠ゾーンで下位足の反転が出ているか」 (lower-frame reversal candle: not implemented)
- K43: 「ブレイク後、ネックラインまで戻って反発したか(レジサポ転換成立)。深さ ATR×0.3〜1.0、戻り回数は1〜2回が理想。」 (about necklines; not used)
## Original slides (read through the local transcriptions of them, not the slide pictures)
- Roadmap slide 7: 「順張り（トレンドフォロー）：トレンドの方向に逆らわず、押し目買い・戻り売りを狙うのが最も勝率が高いアプローチ。」
- Technical slide 9: 「[損切りの買い]+[新規の買い]= 強力な反発（第2波のエントリーポイント）」 (phases: breakout -> pullback to the line -> bounce) -> PB3
- Technical slide 17: 「上位足のトレンド方向に向かって、下位足で反転パターン（ダブルボトム等）が出たところで精密にエントリー。」
- 1H SMA deck (transcription): 「価格が20 SMAに接触、または一時的に割り込むポイント」 (deep pullback), 「価格が20 SMAに寄り付き、反発を確認した瞬間に発砲(エントリー)」 (moving-average pullback: not tested here)
## Owner messages (owner_messages.txt)
- M211: 「よくある流れで、少し戻ってきて、触れるけど、すぐ下がるなら下に行くっていう根拠にも使えるからね」 (return to a broken line, then turn) -> PB3
- owner_decisions 2026-12-24T14:37 (M176): after the last low breaks on the way up, 「買いを探す」. PB1-3 require a higher low, so they do NOT do this.

Read: CLAUDE.md, LESSONS.md; all 70 rows of CORE.csv (text cut at about 200 characters); the technical-slide transcription (slides 4-20); keyword lines of the other transcriptions, LEDGER, owner_decisions, owner_messages; dow_ride, wave_marks, sma_ride/sma_ride2 code.
Not read: slide pictures, owner images, owner messages / LEDGER / owner_decisions in full, the owner 10-step text in full. No separate checker.
