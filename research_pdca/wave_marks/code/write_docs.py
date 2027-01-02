"""Writes SOURCES.md, ASSUMPTIONS.csv and tables/eye_notes.csv. Quotes are copied from CORE.csv by code."""
import csv
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
core = {r["id"]: r for r in csv.DictReader(open(HERE.parent / "materials/CORE.csv", encoding="utf-8-sig"))}

s = ["# SOURCES: what the materials require of a wave / high-low reading", "",
     "Quotes are verbatim. `requirement` is CORE.csv's own English wording; `quote` is the material's sentence.", ""]
for k in ("K13", "K14", "K15", "K16", "K39", "K34"):
    r = core[k]
    s += [f"## {k} ({r['kind']}, {r['origin']})", f"- requirement: {r['requirement']}", f"- quote: 「{r['quote']}」", f"- source: {r['source']}", ""]
s += ["## LEDGER.md", "- L0127: 「h4のダウ状態(HH-HL/LH-LL/range/broken)を確認。判定対象側はこの方向に従う。押し安値(LHL)/戻り高値(LLH)を実体で割らない限り現トレンド継続。」",
      "- L0128: 「上昇=HH(高値更新)とHL(押し安値切り上げ)の連続。下降=LH(戻り高値切り下げ)とLL(安値更新)の連続。崩れた瞬間にダウ転換と判定。」",
      "- L0129: 「上昇トレンドにおける直近のHL。ここを実体で下抜けるまで上昇トレンドは継続する(ダウ理論)。下降トレンドの場合は『戻り高値 (Last Lower High)』。」",
      "- C12: \"Pivot (swing) definition. Doctrine: micro 2-2 / swing 5-5 / major 10-10. Old app: 3 bars each side, prominence 0.3 ATR. This repo's code: 2/5/10 with prominence 0.5 ATR.\"",
      "", "## docs/doctrine_v7.md", "- L436: 「短期の局所高値・安値。スケールは micro(2-2)、swing(5-5)、major(10-10) の3段階で定義。」",
      "- L364: 「高値が2回ほぼ同水準で形成され、間に明確な押し安値がある反転候補形。2山の高値差はATRの0.5倍以内が目安。」 (double top only, not Dow)",
      "", "## Owner's 10 steps (materials/drive/owner_10steps_テキスト.txt)",
      "- step 3: 「ダウ理論で相場構造を見る」: HH, HL, LH, LL, 上昇トレンド, 下降トレンド, レンジ, トレンド転換, ラスト押し安値, ラスト戻り高値, 構造崩壊, フェイラースイング, ノンフェイラースイング",
      "", "## Slides (AI transcription READING.md; slide 6 image of the technical deck opened)",
      "- technical 6: 「高値と安値がそれぞれ切り上がる」「押し安値(Last Higher Low)」「ここを下抜けるまで、上昇トレンドは継続する！」. The figure is a clean drawn zigzag: no swing size, no tolerance.",
      "- roadmap 7: 「上昇=高値と安値が共に「切り上がる」、下降=共に「切り下がる」」",
      "", "## Owner's eye so far (owner_decisions.md)",
      "- M169: 「波: 8 枚中 7 枚「これでいい」。「違う」は 6 番だけ」 (pictures of the BIG wave, not of every high/low).",
      "", "## Read / not read",
      "Read: CLAUDE.md, LESSONS.md, direction_audit README, scene4 core.py and scene.py, CORE.csv (rows found by wave words; K13-16, K34, K39 in full), LEDGER.md (searched; section 2.2 and C12), the two round112 sheets, technical slide 6, parts of owner_messages / owner_decisions.",
      "Not read: the rest of LEDGER.md and of the owner messages, owner_images, the other slide images, PDFs. No separate checker."]
(HERE / "SOURCES.md").write_text("\n".join(s) + "\n", encoding="utf-8")

A = [("W1", "Swing size: reversal of 3 / 2 / 1.5 x ATR14 (ATR at the extreme)", "none; material gives bar counts 2-2/5-5/10-10 (doctrine L436) and K16 says the owner decides"),
     ("W2", "D uses 5 bars each side", "doctrine L436 'swing(5-5)'; which size is the Dow swing is undecided (K16)"),
     ("W3", "D minimum leg 1 x ATR14 (ATR at the new point) from the previous opposite point", "none (given by the task)"),
     ("W4", "Two same-type points in a row: keep the more extreme one (in D this replaces an already known mark)", "none"),
     ("W5", "'Equal' high/low = within 0.5 x ATR14 (ATR at the later point); equal counts as neither up nor down", "K34 gives 0.5 ATR for double top/bottom only; use for Dow is not in the material"),
     ("W6", "Label = last two highs and last two lows: both higher up, both lower down, else none", "doctrine HH+HL / LH+LL; 'none' covering range and mixed is AI"),
     ("W7", "Label here ignores the body-close break of the last pullback low (K14)", "simplification for this count; K14 is a threshold the real reading must include"),
     ("W8", "High/low = bar wick (bid high/low)", "none"),
     ("W9", "H4 cut at New York 17:00, ATR14 as in scene4; data bid 1-minute", "repo convention, not from the material"),
     ("W10", "What 'a person would mark' in eye_notes is the AI's own eye", "none; owner_decisions M310: the owner's view is the model, not the AI's")]
with open(HERE / "ASSUMPTIONS.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["id", "assumption", "material_basis", "status"])
    for a in A: w.writerow([*a, "AI assumption — owner to decide"])

# figure, closest, A, B, C, D
N = [
("h4_01","B","misses every pullback of 03/04-03/23 and 04/01-04/20 (one straight line each); 03/31 low known about a week late","close; skips the 04/01-04/06 pause; a few 03/11-03/22 dips are small","noise 03/08-03/10, 03/25-03/31, after 04/20","mostly fine; misses the 03/21 dip, adds small steps 04/01-04/06; each mark 5 bars late"),
("h4_02","D","misses the steps of 06/06-06/15; 05/25 low and 04/29 high known about a week late","adds one-candle spikes 05/12, 05/19; tight zigzag 06/09-06/13","far too many marks in 05/02-06/01 and 06/08-06/15","close; a few very small legs 05/23-05/27; no mark on the 06/02 pause"),
("h4_03","B","one straight line 08/24-09/07; misses 08/03-08/05 swings; many marks known late","close; small extras 07/22, 08/03; no mark on the 08/29 shelf","marks almost every wiggle","misses the obvious 07/29-07/30 bounce; marks the 08/29 shelf that B skips"),
("h4_04","B","misses the 11/08-11/10 bounces; highs after 10/24 known 3-4 days late","close; extra spikes around 11/09","noise 09/27-10/05 and 10/19","misses the obvious 10/21-10/24 crash-and-bounce (one line over it)"),
("h4_05","B","misses the 01/11 high; 12/20 low known about a week late and the 01/24 high about two weeks late","close; small extras 12/28 and 01/27-02/02","noise in the 01/04-01/06 base and the late-January range","cleanest, but misses the obvious 12/19 high just before the crash"),
("h4_06","B","misses 02/17 pullback and the 03/16-03/24 swings","close; a few small ones 02/08-02/10","far too many","close; misses 02/09-02/10 swings and the 03/13 bounce"),
("h4_07","D","clean big shape but skips the 04/21 bounce and the 06/19 step","tight zigzag noise 05/26-06/02","noise 05/26-06/13","close; small steps 05/16 and 05/24; marks known 5 bars late"),
("h4_08","B","misses 07/17-07/19; 07/21 high known about a week late","close; small extra 08/10","far too many around 08/15-08/23","misses the obvious 07/28 BOJ spike high; extra 08/04-08/07"),
("h4_09","B","fair; misses the 10/23-10/24 swings and knows 10/13 high days late","close; two one-candle swings 09/22 and 10/30","noise 09/11-09/15 and 10/05-10/11","one bar (10/03 spike) marked as both high and low, drawing a vertical line"),
("h4_10","B","highs known very late (11/23, 01/19); misses small December turns","close; small extras 01/02 and 01/22","far too many","close; extra small legs 12/14-12/18; misses 01/02"),
("h1_01","B (close call with D)","misses 03/10-03/11 and 03/18 turns; lows known half a day late","fine; no mark between 03/11 and 03/15 (little to mark)","noise everywhere","misses the 03/10 afternoon and 03/17 morning highs; 5 bars late"),
("h1_02","B","10/24 high known about four days late; misses the 10/24-10/26 steps","close; misses the 10/25-10/26 steps","noise in the flat parts","vertical line on the 10/24 spike bar; misses the obvious 10/21 night V-bounces"),
("h1_03","B (close call with D)","too coarse for two weeks; lows 04/18-04/20 known a day late","close but small spikes 04/18, 04/26; no mark for the 04/28 rally top","noise, though the only row that marks the 04/28 top","cleaner, but misses the sharp 04/27 low; no mark for the 04/28 top"),
("h1_04","D","misses the 06/19 and 06/28 turns","small zigzags 06/20-06/23","far too many","close; misses a few one-candle turns (06/20, 06/23); 5 bars late"),
("h1_05","D","one line 09/21-09/26 over a clear 09/22-09/25 swing","close; cluster of tiny marks on 09/28","noise 09/18-09/19 and 09/28","close; misses the 09/28 small swings (probably right to); 5 bars late"),
("h1_06","B","11/22 high known about three days late; misses 11/20 and 11/24 turns","close; a few small ones 11/27","noise 11/27 and 11/29","marks 11/21 as the high instead of the higher 11/20 rebound top; misses 11/21 morning V"),
]
with open(HERE / "tables/eye_notes.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["figure", "closest_by_AI_eye", "A_3atr_wrong", "B_2atr_wrong", "C_1.5atr_wrong", "D_fractal5_wrong", "judge"])
    for n in N: w.writerow([n[0] + ".png", *n[1:], "AI eye, not the owner; dates approximate (read off the axis, JST)"])
