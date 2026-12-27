# SOURCES: what the materials require of a wave / high-low reading

Quotes are verbatim. `requirement` is CORE.csv's own English wording; `quote` is the material's sentence.

## K13 (must, owner)
- requirement: Market structure is classified by Dow theory from confirmed swing highs and lows (HH, HL, LH, LL) into uptrend, downtrend or range on each timeframe, and the swings used are drawn.
- quote: 「3. ダウ理論で相場構造を見る / 上昇トレンド / レンジ / 上昇=HH(高値更新)とHL(押し安値切り上げ)の連続。下降=LH(戻り高値切り下げ)とLL(安値更新)の連続。」
- source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 33,38,40; docs/doctrine_v7.md line 400 (LEDGER L0907); LEDGER L0127 L0128

## K14 (threshold, doctrine)
- requirement: A trend continues until the last pullback low (or last rally high) is broken by a candle body close; a wick alone is not a break.
- quote: 「ラスト押し安値 / 構造崩壊 / 押し安値(LHL)/戻り高値(LLH)を実体で割らない限り現トレンド継続 / ヒゲのみの抜けは崩れと見なさない。」
- source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 42,44; docs/doctrine_v7.md line 268,396 (LEDGER L0907); LEDGER L0127 L0129 L0258

## K15 (must, owner)
- requirement: Dow structure is a reason for the trade direction, not only a label: entry direction must equal the Dow direction of the stated timeframe.
- quote: 「4. ダウ理論は分類だけでなく売買根拠として使えているか」
- source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 172 (LEDGER L0918); 10-step text, "特に確認すること" item 4

## K16 (show_owner, doctrine)
- requirement: Which swing size (2-2, 5-5 or 10-10 candles) is the Dow swing on each timeframe is not stated, and old app and this repo used different definitions: the owner sees sample charts of the swings and decides.
- quote: 「スケールは micro(2-2)、swing(5-5)、major(10-10) の3段階で定義。」
- source: docs/doctrine_v7.md line 436; LEDGER CONFLICT C12, L0274

## K39 (must, owner)
- requirement: The waveform must be recognised as a shape, the method of the old app must be checked and reused where usable, and recognition is proven on charts the owner can see.
- quote: 「とりあえず、波形を確実に認識できる方法を考えて、あと前のアプリもどうやったか確認して、じゃないと勝率は上がりません。 / 使える情報は使え」
- source: research_pdca/materials/owner_messages.txt line 358,503; owner_messages M109 M071-M074; LEDGER L0263 L0268 (C15)

## K34 (threshold, doctrine)
- requirement: Double top/bottom: the two peaks (bottoms) are at almost the same level, within about 0.5 ATR, with a clear opposite swing between them.
- quote: 「2山の高値差はATRの0.5倍以内が目安。 / 2山の安値差はATRの0.5倍以内が目安。」
- source: docs/doctrine_v7.md line 364,368; LEDGER L0251 L0252 (C8: old app used 0.6)

## LEDGER.md
- L0127: 「h4のダウ状態(HH-HL/LH-LL/range/broken)を確認。判定対象側はこの方向に従う。押し安値(LHL)/戻り高値(LLH)を実体で割らない限り現トレンド継続。」
- L0128: 「上昇=HH(高値更新)とHL(押し安値切り上げ)の連続。下降=LH(戻り高値切り下げ)とLL(安値更新)の連続。崩れた瞬間にダウ転換と判定。」
- L0129: 「上昇トレンドにおける直近のHL。ここを実体で下抜けるまで上昇トレンドは継続する(ダウ理論)。下降トレンドの場合は『戻り高値 (Last Lower High)』。」
- C12: "Pivot (swing) definition. Doctrine: micro 2-2 / swing 5-5 / major 10-10. Old app: 3 bars each side, prominence 0.3 ATR. This repo's code: 2/5/10 with prominence 0.5 ATR."

## docs/doctrine_v7.md
- L436: 「短期の局所高値・安値。スケールは micro(2-2)、swing(5-5)、major(10-10) の3段階で定義。」
- L364: 「高値が2回ほぼ同水準で形成され、間に明確な押し安値がある反転候補形。2山の高値差はATRの0.5倍以内が目安。」 (double top only, not Dow)

## Owner's 10 steps (materials/drive/owner_10steps_テキスト.txt)
- step 3: 「ダウ理論で相場構造を見る」: HH, HL, LH, LL, 上昇トレンド, 下降トレンド, レンジ, トレンド転換, ラスト押し安値, ラスト戻り高値, 構造崩壊, フェイラースイング, ノンフェイラースイング

## Slides (AI transcription READING.md; slide 6 image of the technical deck opened)
- technical 6: 「高値と安値がそれぞれ切り上がる」「押し安値(Last Higher Low)」「ここを下抜けるまで、上昇トレンドは継続する！」. The figure is a clean drawn zigzag: no swing size, no tolerance.
- roadmap 7: 「上昇=高値と安値が共に「切り上がる」、下降=共に「切り下がる」」

## Owner's eye so far (owner_decisions.md)
- M169: 「波: 8 枚中 7 枚「これでいい」。「違う」は 6 番だけ」 (pictures of the BIG wave, not of every high/low).

## Read / not read
Read: CLAUDE.md, LESSONS.md, direction_audit README, scene4 core.py and scene.py, CORE.csv (rows found by wave words; K13-16, K34, K39 in full), LEDGER.md (searched; section 2.2 and C12), the two round112 sheets, technical slide 6, parts of owner_messages / owner_decisions.
Not read: the rest of LEDGER.md and of the owner messages, owner_images, the other slide images, PDFs. No separate checker.
