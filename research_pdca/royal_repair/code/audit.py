"""Writes FIDELITY_AUDIT.csv. Judged by opening the code (a comment is not evidence).
I = implemented (changes entries / stops / targets, or for record rows writes the record), P = partial, M = missing.
A threshold / forbid row that is only recorded in a column is P."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CORE = HERE.parent / "materials/CORE.csv"
W, R, O, G, C = "deck_wave/code/", "royal_repair/code/", "zone_year2/check/own.py:", "ground.py:", "core_rows.py:"

# id: (deck, where, note, current, note, repaired, note)
T = {
 1: ("P", C+"fundamentals", "column is 'not collected' 100%; never used as environment", "M", "", "M", "not computed"),
 2: ("P", W+"data/calendar.csv, filters.py:calendar", "FOMC/BOJ/ECB/BOE/CPI/PCE/NFP/GDP 2022-01..2025-06; no speeches", "M", "no calendar", "P", "same calendar"),
 3: ("I", W+"filters.py:News.near -> tables.py:gate", "60 min", "M", "", "I", "lists.py:common"),
 4: ("P", W+"filters.py:NEWS_MIN", "60 used, stated as undecided", "M", "", "P", "60 used"),
 5: ("I", W+"filters.py:in_band -> tables.py:gate", "158-162 long refused; statements not collected (column)", "M", "", "I", "lists.py:common"),
 6: ("P", W+"filters.py:sharp", "ATR x3 counter bar within 4/6 bars only (AI); no crisis mode", "M", "", "P", "same"),
 7: ("I", W+"scan.py:Ctx.records", "dir_W/D/H4/H1 recorded (not a condition)", "P", "own.py:detect uses D/H4/wave only; no W, not recorded", "P", "D/H4/wave as condition; W/H1 not written"),
 8: ("I", W+"scan.py:Ctx.ok, mainline.py:main_line", "weekly not counted (K12 open)", "I", O+"detect ok[]", "I", "zonefirst.direction_ok"),
 9: ("P", C+"reached; zonefirst.py", "main lists: pattern first, zone only a column", "P", "zone first, then an up candle; no pattern or S/R", "I", "triple/A lists: zone first; B/C lists not by design"),
 10: ("P", G+"Ground.walls", "columns only", "M", "", "M", ""),
 11: ("P", W+"mainline.py:main_line", "owner said follow 4h (M164); code requires daily same, state has no 'range'", "M", "daily must agree", "P", "same"),
 12: ("M", "", "owner undecided; no rule", "M", "", "M", ""),
 13: ("I", G+"label", "HH/HL/LH/LL columns", "P", "direction by swing break, no HH/HL record", "P", "direction only"),
 14: ("I", W+"data.py:states", "body close", "I", O+"direction", "I", "data.py:states"),
 15: ("I", W+"data.py:states", "", "I", O+"direction", "I", ""),
 16: ("M", "", "swing size not decided by owner (5-5 used)", "M", "", "M", ""),
 17: ("P", G+"owner_lines; slant.py:Pivots.lines", "owner function; start not always the period extreme (column anchor_not_edge)", "M", "no slanted lines", "P", "lines_test.py:slanted (period low, 20 bars; touches counted)"),
 18: ("P", G+"owner_lines TOP_K", "keeps 3 per side, not only the steepest", "M", "", "P", "all period-low lines, one entry per scene"),
 19: ("M", "", "0.6 ATR is AI; owner undecided", "M", "", "M", "0.5 ATR AI"),
 20: ("P", G+"owner_columns", "lost-line counts recorded", "M", "", "M", ""),
 21: ("P", G+"owner_lines body", "column only; not decided", "M", "", "M", ""),
 22: ("I", W+"slant.py, tri_slant.py", "slanted lines and necklines used for entries", "M", "horizontal/slanted lines not used", "I", "necklines, wedges, flip line, lines_test.py"),
 23: ("P", W+"scan.py:Lines.setups", "touches>=2 is the only condition; 3+ 'strong', round number, broken count are recorded and never used", "M", "no lines", "P", "lines_test.py compares 1/2/3+ bounces; round/broken filters not applied"),
 24: ("P", W+"scan.py:Lines.run", "lines: touch zone + candle; pattern entries: no zone wait", "P", "zone wait + up-close bar", "P", "A and line lists wait then candle; B-only does not"),
 25: ("P", W+"tri_slant.py (inside the two lines no entry)", "only for its own triangles", "M", "", "P", "inherited for triangles"),
 26: ("M", "", "owner undecided", "M", "", "M", ""),
 27: ("P", W+"signs.py:measure; mainline.py:add_signs", "3 signs recorded, not required", "M", "", "M", ""),
 28: ("I", W+"scan.py:Shapes.breaks_at, cont", "0.3 ATR + next bar", "M", "no line break", "I", "same patterns"),
 29: ("P", C+"axes", "column; no band width", "M", "", "P", "A & B & C; band widths AI"),
 30: ("P", C+"axes", "count column; not enforced", "M", "", "P", "lists per axis count; 1 axis not refused (compared)"),
 31: ("P", G+"Ground.fib", "column; not an entry condition in the main lists", "P", ">=50% (to 78.6), not 50-61.8", "I", "zonefirst.visits (margin AI)"),
 32: ("P", G+"Ground.fib", "owner fixed it (M167/M168/M164); 250-bar start is AI", "P", "own wave", "P", "turn-start to latest extreme; charts not approved"),
 33: ("I", W+"scan.py:double_bottoms, inverse_hs", "neckline body break required; triple top not a separate entry", "M", "no patterns", "I", "same"),
 34: ("I", W+"scan.py:double_bottoms tol", "0.5 ATR", "M", "", "I", ""),
 35: ("P", W+"scan.py:inverse_hs", "owner judged 24 shapes (M169/M170); head 0.5 ATR is AI", "M", "", "P", ""),
 36: ("I", W+"scan.py:Lines.setups/run", "held twice, broken, returned", "M", "", "I", "K.flip_pairs via zonefirst.Flips; scan lines"),
 37: ("M", "", "owner undecided; ATR x0.5 AI", "M", "", "M", "0.5 ATR AI"),
 38: ("P", C+"SETUPS", "static table; removes nothing; flags/triangles/wedges outside the main list (against M162 Q4)", "M", "", "P", "flags/triangles/wedges count as B; channel not made"),
 39: ("P", W+"scan.py patterns, pics*.py", "owner saw shapes (M169); current entries not approved", "M", "", "P", "8 cards, not approved"),
 40: ("P", W+"scan.py:Lines.run; "+C+"confirm", "pattern entries needed no candle and no zone", "P", "up-close bar only", "I", "lists.py:candle_ok on break or entry bar"),
 41: ("P", C+"candle_types", "names written to a column; removed nothing; big candle = 1 ATR (glossary says 2)", "M", "", "P", "pin/engulf/body>=1ATR required; harami/wicks not entry types; candle not named on cards"),
 42: ("P", C+"body_test", "column only", "M", "up close only", "I", "lists.py:candle_ok"),
 43: ("P", W+"scan.py:Shapes.returns; "+C, "entry_strategy written; depth not enforced", "M", "", "M", "break entries and line returns only; not written"),
 44: ("I", W+"scan.py:Ctx.records", "indicators never decide", "I", "no indicators", "I", ""),
 45: ("I", W+"scan.py:Ctx.records", "not used", "I", "not used", "I", "not used"),
 46: ("M", "", "settings not decided (25EMA/MACD recorded)", "M", "", "M", ""),
 47: ("P", G+"Ground.features (8 items)", "written; fundamentals always unknown; some items cannot disagree", "M", "", "M", "not computed"),
 48: ("P", G+"e_disagree", "count column; not enforced", "M", "", "M", ""),
 49: ("P", G+"five", "column", "M", "", "M", ""),
 50: ("P", G+"six_block", "columns; not enforced", "M", "", "M", ""),
 51: ("M", "", "owner undecided", "M", "", "M", ""),
 52: ("I", W+"scan.py:Ctx.row", "fixed at signal", "I", O+"entry_row", "I", ""),
 53: ("P", W+"scan.py:shape_row, Lines.run", "pattern stop ok; horizontal line used the wick (defect b)", "M", "78.6% distance x1.5 (against M257)", "I", "pattern end / line body close / trendline 0.5 ATR / 78.6% body"),
 54: ("I", W+"scan.py:shape_row", "structure based", "M", "distance multiplied", "I", ""),
 55: ("I", W+"scan.py P[buf]=0.5", "owner M164", "M", "", "I", ""),
 56: ("I", W+"tables.py:gate", "RR>=2", "M", "reward far below risk", "I", "run.py:make (lines_test main rows: separate 2R row)"),
 57: ("I", W+"scan.py:Ctx.row target", "push-start high; nearest line only a column (M162 Q7)", "M", "20% of the distance", "I", "latest extreme / recent opposite high"),
 58: ("M", "", "management, lot size undecided", "M", "", "M", ""),
 59: ("M", "", "no trade review", "M", "", "M", ""),
 60: ("M", "", "no owner approval", "M", "", "M", ""),
 61: ("P", W+"charts.py; README", "charts looked at; not approval charts", "M", "", "P", "8 cards opened and judged"),
 62: ("P", "deck_wave/FIDELITY.csv, ASSUMPTIONS.csv", "not all material read", "M", "", "P", "AI assumptions listed in PLAN.md"),
 63: ("M", "", "no PREREG", "P", "confirm_2024/PREREG.md (after the search)", "P", "PLAN.md before computing; not a registration"),
 64: ("P", "deck_wave/README.md", "", "P", "", "P", "README.md"),
 65: ("M", "", "no win rate there (experiment_1y shows break-even)", "I", "confirm_2024 shows it", "I", "tables column breakeven_win"),
 66: ("M", "", "owner not asked", "M", "", "M", ""),
 67: ("M", "", "moved on without cause/countermeasure", "M", "royal road dropped without asking (M293-M296)", "P", "this repair; causes in README"),
 68: ("I", "order of work", "waveform first", "M", "waveform part dropped", "I", ""),
 69: ("P", "README", "", "P", "", "P", "README limits"),
 70: ("P", W+"data.py spread_at", "data spread only; owner not confirmed", "P", "0.4 floor, 1 min delay", "P", "data spread, floor 0.4"),
}
assert len(T) == 70
rows = list(csv.DictReader(open(CORE, encoding="utf-8-sig")))
word = dict(I="implemented", P="partial", M="missing")
with open(HERE / "FIDELITY_AUDIT.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["id", "kind", "requirement", "royal_road_deck_wave", "deck_wave_code_opened", "deck_wave_note",
                "current_zone_E2", "current_note", "royal_repair", "repair_note", "deck_FIDELITY_claims"])
    claim = {r["id"]: r["status"] for r in csv.DictReader(open(HERE.parent / "deck_wave/FIDELITY.csv", encoding="utf-8-sig"))}
    for r in rows:
        d, where, note, c, cn, p, pn = T[int(r["id"][1:])]
        w.writerow([r["id"], r["kind"], r["requirement"], word[d], where, note, word[c], cn, word[p], pn, claim[r["id"]]])
for name, k in (("deck_wave", 0), ("current", 3), ("repaired", 5)):
    print(name, {word[x]: sum(v[k] == x for v in T.values()) for x in "IPM"})
print("claimed implemented", sum(v == "implemented" for v in claim.values()),
      "claimed but not", [i for i, v in claim.items() if v == "implemented" and T[int(i[1:])][0] != "I"])
