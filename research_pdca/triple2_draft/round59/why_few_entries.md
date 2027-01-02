# 回数が少ない原因の調べ(元のスライドを読む前に行ったもの)

**Scope.** Code read from commit 0f28272. I opened no price data or outcomes and ran no study code. Counts come from existing tables. "Old" means counted before round 55, so use it only for direction and size, and never add the numbers up. Verdicts are the skeptic's: every finding had one, so none is unverified. My own corrections are marked "Synth".

**Headline**
- **No confirmed fix has a measured gain that reaches either target.**
- **Big wave:** the whole-wave definition caps it. Old round40/funnel.csv has only 30 separate pushes reaching 38.2% in 3.5 years (0.165 a week).
  - Round40 also built the "missing" methods, with every line of two touches allowed. All of them, plus the last-leg version, gave at most 53 opportunities, or 0.29 a week. The goal is 1.
- **Small wave:** the largest measured single changes are the 4-hour filter off (+161 on 328, old) and the band to 78.6% (321→518). Both are owner questions, not fixes.
- The largest unmeasured item is the daily/weekly direction fault (1.1).

## 1. Confirmed contradictions to fix now

| # | IDs | What is wrong (code) | Source words | Change | Effect on entries |
|---|---|---|---|---|---|
| 1.1 | waves-01 | After a sharp V-turn, daily/weekly stays "down" through higher highs and higher lows (mirror for up). small structure.py:134-147, big common.py:185-198 | doctrine:400 「上昇=HH…とHL…の連続」 | End the override once a higher high and a higher low are confirmed after the break. Leave the mixed (range) case to Q3. Test on invented bars, both sides. | **Unknown, possibly large, either sign.** In the old small funnel this gate drops 4,839 of the 11,477 rows reaching it; how many wrongly is unknown. |
| 1.2 | zone-04 | One close a hair beyond the far edge deletes a flip line for good. small rules.py:199-200, big lines.py:140-141, lastleg.py:102 | doctrine:316 「ATR×0.3 以上」「次足の方向継続」; :165 「3回以上…信頼度大幅低下」; CORE K28 | Use the existing `broken_now` test (0.3 ATR plus next candle). Leave the between-touches test alone; it is defensible. | Unknown, likely up. Old small funnel: "two grounds" drops 1,206 of 2,406 rows, for all causes. |
| 1.3 | waves-10 = zone-03 | The last-leg list deletes returns to flag/triangle/wedge lines and all symmetrical triangles. lastleg.py:143 | M162 「フラッグ等も数える」「両方を別々に記録」; 10 steps 「シンメトリカルトライアングル」 | Remove the deletion. Keep the list separate from the main count. | **+20 entries / 18 opportunities** in that list (round40, old; base 37/31). Main 12 unchanged. |
| 1.4 | pattern-06 | Harami and long-wick candles never satisfy the reversal check. small rules.py:208-219, big candles.py | 10 steps, step 6 「はらみ足」「上ヒゲ/下ヒゲ」; doctrine:448 「実体より明確に長い」 | Accept both types in the zone, wick in the entry direction only. The wick ratio and what confirms a harami go to Q7. | Unknown. Nearest: ratio 2→1.5 gives +14 on 328 (old). |
| 1.5 | pattern-03 | A sideways box is not a flag. small shapes.py:24-33, big shapes.py:29-38 | doctrine:384 「強い推進波の後の小幅レンジ」 | Accept the flat range. | Unknown. Changing the tilt number gives only +6/−8 (old), but that does not cover the box. |
| 1.6 | zone-10 | The five-axis "Dow" vote uses the wave frame, not a higher frame. small rules.py:436 | doctrine:181 「上位足のトレンド方向と整合」 | Take it from the higher frame, but **show the owner first**: 4-hour agreement is already required, so this vote becomes free. | Up; at most 234 rows (not entries) in the old funnel. |
| 1.7 | zone-07 | Horizontal support is searched only around the stop price. small rules.py:416-420, big record.py:216-222, 290 | doctrine:233 「反発を裏付けるライン」 | Search where price turned (the low or zone). | Unknown, likely small. Widening the stop window gives +10 (old). |
| 1.8 | zone-06 | Overlap is measured from the shape, never from the Fibonacci zone. small rules.py:399-407, big record.py:241 | M162 Q2 「帯の少し外でもよい」 (option A it was set against names the 50–61.8% band) | Record the distance to the zone now. Use it as a test once the width is answered (Q8). | Either sign, unknown. Changing the current width moves it only ±11 (old). |
| 1.9 | waves-08 | Small wave: the wave start can be the edge of the 250-bar window. structure.py:153-156 | M164 「流れの始点から」; M168 | Add the edge guard the big study has (finder.py:121-131). | **Falls:** 121→109 opportunities when widened to 2,000 bars (round41, old). |

**Missing entry methods.** Confirmed, but show a picture before building, and count each one separately.
- **1.10 Fibonacci zone + flip line + reversal candle, no shape** (zone-01 = pattern-01; doctrine:496).
  - Big, old round40: whole wave 0, last leg 1. With any two-touch line: 4 and 8.
  - Small: unknown. Round21 counted the candle alone, without the flip line, so it is only an upper bound.
  - Synth: the readers called this large. For the big wave it is not.
- **1.11 Shape + flip line with a pullback shallower than 38.2%** (pattern-25; doctrine:109, K09).
  - Big, old: 1, at most 10. Small: unknown.
- **1.12 Break of, or return to, a horizontal line** (pattern-02; doctrine:131, 416, 755).
  - Big, old: break after build-up 0; horizontal × slanted crossing 1, at most 14. Small: unknown.
  - The stops-beyond-the-line sign cannot be measured with this data.

## 2. Rules beyond the words that can be removed

| # | IDs | Rule | Effect |
|---|---|---|---|
| 2.1 | pattern-08 = exits-01 | Big: a row that fails 2x still uses up the push (rules.py:283 runs before :288). Test 2x first, as the small study does. The 2x rule is unchanged. | Unknown alone. Removing the whole once-per-push rule gives 12→22 (version 2: 9→15). |
| 2.2 | pattern-24, A90 half | Small: a double bottom is refused when a head-and-shoulders also fits (rules.py:489) | +17 on 328 (old) |
| 2.3 | pattern-18 | Length and age limits (136 bars; line not extended past its own length) | 136 cap: small 321→356, big 12→13. The own-length rule: unknown. |
| 2.4 | pattern-15 | The shape must sit on the deepest bar | Unknown (P11 is marked 未計測) |
| 2.5 | pattern-09 | Big: the first neck break blocks all other necklines (finder.py:337, 376) | Unknown. The one-line-per-push rule may still block them. |
| 2.6 | pattern-13 | Big: the bounce must close above the prior high | 22→22, version 2 15→16 (old) |
| 2.7 | pattern-11 | Price must run away 0.3 ATR before a return counts | Big 22→22 (old). Small −15 when the distance is set to 0 (old). Not a cause of scarcity. |
| 2.8 | pattern-10, pattern-12 | Big: 2-hour wait; stop at the third return | Zero |
| 2.9 | exits-10, second half | Big: a next-bar wick below the shape low cancels the entry even without reaching the stop (rules.py:144) | Unknown |

## 3. Looser than the words: tighten even though the count falls

| # | IDs | Looseness | Change | Effect |
|---|---|---|---|---|
| 3.1 | waves-06 / exits-18 | Big ignores an opposite weekly (rules.py:154-158). **Verdicts split:** confirmed in one, unclear in the other. 10 steps: 「週足 / 日足 / 4時間足 / 1時間足」「上位足に逆らわない」 | After 1.1, stop entries against the weekly. Synth: the "日足と4時間足" wording is the AI's question heading, not the owner's words. | Weekly alone unknown. Weekly, daily and 4-hour together: 17→12 (old). |
| 3.2 | zone-16 | Big: ground A comes from the deepest wick, even if the flag itself is elsewhere (rules.py:59). doctrine:332 「同一価格帯で重なる」 | Require the shape's own low to be in the zone; the edge is set by Q1. | Old: 38.2–78.6% no change; 50–61.8% 44→24 entries, 15→13 scenes. |
| 3.3 | zone-08 | A slanted support counts at any distance below. small rules.py:411-415, big record.py:205-209 | Require nearness; the width is Q8. | Small, 0.5 ATR from the low: about 5 of 268 (old). Big unknown. |
| 3.4 | exits-04 | A broken daily/weekly support overhead is not a wall. doctrine:460 | Count proper three-step flips as walls. | Falls, unknown. |
| 3.5 | exits-14 | A crash spread over several candles, then its first rebound, is not detected. doctrine:57, 71, 85 | Detect "fall, then first rebound". Larger candles already catch part of it. | Falls, unknown. |
| 3.6 | pattern-20 | Build-up: big has no time window, and neither study requires narrowing. doctrine:134 「ブレイク直前に…エネルギー蓄積」 | Require it just before the break. The measure needs a picture. | Small, window 60 or 240 bars: 0 (old). The rest unknown. |
| 3.7 | exits-17 | Big does not block ECB/BOE. 10 steps, step 1 | Block them, as the small study does. | Big unknown. Small, dropping ECB, BOE, PCE and GDP: +2 (old). |
| 3.8 | exits-16 | Big: a missing calendar passes silently in the entry lists; three untimed CPI dates never block | Stop with an error; use 08:30 New York as small does. | Unknown, likely near 0 while the file is present. |
| 3.9 | waves-15 = exits-15 | Buys allowed above 162 yen. doctrine:49 「158超では新規ロング…を控え」 | Block everything from 158 up. | Not checked. |
| 3.10 | pattern-04 | No test that a strong push came before a flag. doctrine:384 | Do not add a filter (M170). Ask Q6. | Unknown; 11 of the big 12 are flags, triangles or wedges. |

Also correct the FIDELITY marks: K10 and K06 are too strong in both studies, and the big K10 text still says 15-minute ATR.

## 4. Only the owner can answer (one picture each, by likely effect)

1. 「61.8%より深く、78.6%まで戻った所でも入りますか。ヒゲだけが線を越えた時はどうですか。」 small 321→518. The wick part is unknown. (waves-03, zone-15)
2. 「小さい波でも、4時間足が直前の安値を割った後、まだ上げの途中なら買いを探しますか。」 4-hour filter off: +161 on 328 (old). (waves-04)
3. 「入る時の向きは、どの足で見ますか。週足と1時間足が逆なら、やめますか。山と谷がばらばらの時は、レンジと見ますか。」 Direction one frame up instead of 4-hour: 177 against 155 opportunities (round41, old). Stopping against the 1-hour hits 120 of 334 (old). (waves-02, 05, 12; exits-18)
4. 「大きい波は、日足の波や、最後の上げだけの波でも入りますか。」 Last leg: 37 entries, listed separately (old). Daily wave unknown. (waves-11, waves-09 = zone-02)
5. 「利確は、一番近い線、一番新しい山、波の端のどれですか。『すぐ抜ける』はどれくらいですか。」 small 200 near, 321 far. (exits-05, 06, 19)
6. 「この形は旗ですか。線に当たる点はいくつ要りますか。前に強い上げが要りますか。」 Two points instead of three: +152 on 328 (old). (pattern-04, 05, 19)
7. 「はらみ足は、出ただけで合図ですか。ヒゲは胴の何倍なら長いですか。入る足も強い足でないとだめですか。」 Requiring a strong entry candle: big 17→7 (old). (pattern-06, pattern-07)
8. 「線と帯は、どこまで離れていても重なったと見ますか。」 (zone-06, zone-08)
9. 「一度しか止まっていない日足の山も、大きな壁ですか。どれくらい近いとやめますか。」 Wall gate: 96 of 6,638 rows (old), so small. (waves-14 = zone-12 = exits-02; exits-03)
10. 「線を抜けて、すぐ戻ってきた時も入りますか。その首の線は、役目が変わった線と数えますか。」 (pattern-14, zone-11, zone-05)
11. 「2本の線がほとんど平行でも、間では入りませんか。どの足で抜けたら入れますか。」 Rule off: +1 (old). (zone-13 = exits-12; zone-14 = exits-11)
12. 「二つ目の底が高い時、損切りはどちらの底の下ですか。」 (exits-08)
13. 「大きい波で入る足は、5分足のままでいいですか。15分足ですか。」 (pattern-26)
14. 「売りも、4時間足が上を向いた後に探しますか。」 No: 12→9. Until he answers, make version 2 the headline count. (waves-07, pattern-21)

Lower priority, also unsettled:
- waves-13: how far down the wave frame may go
- zone-09: use the next line when the steepest is broken
- zone-18: "strong" break; 0.5 or 1.5 ATR changes only −1/−7 (old)
- exits-13: which chart shows a crisis
- pattern-16, 17, 22, 23

## 5. Refuted
- zone-17: the source itself makes the four filters compulsory for horizontal lines. Only the way breaks are counted remains open.
- exits-07: 2x is a minimum to satisfy, not a place to put the target.
- exits-09: the owner's drive report also uses the farther of two stops for flags. (Weak: skeptic and Synth both note the report's prose says "or", and one reader thought it AI-written.)
- pattern-20, "too strict" half: rising lows are part of the required sign.
- pattern-24, A91 half: the rule practically never fires.
- exits-10, first half: a shape ending when price touches its stop has support in the words.
- waves-13, half: 1-hour and 4-hour lines are looked at.

## 6. What no reader covered
- **The two original slide decks.** The local files are 12-byte placeholders, so the original material is still unread.
- **LEDGER.md and the raw owner-message files.** The design report was read only in parts, and whether it counts as a source is unsettled.
- **Step 1 beyond the calendar:** rates, central-bank stance, currency strength, DXY, VIX.
- **Step 7:** whether the moving-average and MACD votes match Granville, crosses and histogram. This matters: votes off cuts small 328→159 (old).
- **Failure swings, false breaks and lot size** (one third at 38.2%).
- **The MSA/cycle method** (M174) and the owner's "bigger points".
- **Code not checked against the words:** charts, both report.py files, and the last-leg wave start (LL01).
- **Round40 and round41 tables.** The readers did not list them, so they missed that several "missing methods" were already counted.
- **Combined effect** of all fixes, and any real-bar count for 1.1, 1.2, 1.4 and 1.5. Next step: count those four without outcomes, one at a time and then together, reporting entries lost as well as gained.
- **Uncommitted edits** now being made in both studies.
