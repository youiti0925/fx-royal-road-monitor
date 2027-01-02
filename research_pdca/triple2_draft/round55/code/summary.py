"""55回目: 点検の表(checks_small.csv・checks_big.csv)の「失敗」を数え、1件ずつ faults.csv に残す。  python summary.py"""
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent.parent
x = pd.read_csv(OUT / "checks_small.csv", encoding="utf-8-sig")
b = pd.read_csv(OUT / "checks_big.csv", encoding="utf-8-sig")
T = lambda s: s.fillna(False).astype(str).isin(["True", "1", "1.0"])
SMALL = dict(stop_hit=T(x.stop_hit), new_low=T(x.new_low), shoulder_low_wick=T(x.shoulder_low), shoulder_close=T(x.shoulder_close),
             head_not_lowest=T(x.head_not_lowest), used=x.used > 0, used_after_made=x.used_after_made > 0, failed_bars=x.failed_bars > 0,
             still_outside=T(x.still_outside), not_a_break=T(x.not_a_break), break_bar_other_colour=T(x.break_back), below_failed_peak=T(x.below_failed_peak),
             broke_not_ok=~T(x.broke_ok), breaks_that_top=T(x.breaks_that_top), higher_top_between=x.higher_top_between > 0,
             left_other_side=x.left_other_side > 0, left_other_side_any=x.left_other_side_any > 0, back_in_03=x.back_in_03 > 0, back_in_closes=x.back_in_closes > 0)
BIG = dict(line_faults=b.line_faults.fillna("") != "", stop_hit=T(b.stop_hit), shoulder_or_bottom_wick=T(b.shoulder_or_bottom_passed), used=b.used > 0,
           failed_bars=b.failed_bars > 0, still_outside=T(b.still_outside), not_a_break=T(b.not_a_break), broke_not_ok=~T(b.broke_ok),
           top_between=b.top_between > 0 if "top_between" in b else b.used < 0, left_other_side=b.left_other_side > 0, back_in_03=b.back_in_03 > 0)
rows = []
for wave, d, flags, groups in (("小", x, SMALL, [("far", x.target == "far"), ("near", x.target == "near")]),
                               ("大", b, BIG, [("ver1", b.ver == "ver1"), ("ver2", b.ver == "ver2")])):
    for name, f in flags.items():
        print(wave, name, {g: int((f & m).sum()) for g, m in groups})
        for r in d[f].to_dict("records"):
            rows.append(dict(wave=wave, test=name, **{k: r.get(k) for k in ("target", "ver", "ladder", "time", "side", "etype", "kind", "form", "failed_bars",
                                                                             "still_outside", "prev_close_atr", "below_failed_peak", "left_other_side_any",
                                                                             "left_worst", "back_in_closes", "back_in_worst", "line_faults", "entry", "stop")}))
pd.DataFrame(rows).to_csv(OUT / "faults.csv", index=False, encoding="utf-8-sig")
