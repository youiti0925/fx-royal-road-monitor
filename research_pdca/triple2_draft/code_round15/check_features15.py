"""15回目の点検(作った人とは別)。features.md のしきい値を、今回新しく目で判定した A・B の行に当てる(選び直さない)。
特徴は features.py の measure をそのまま使う(判断の足までの足だけ)。勝ち負けは計算しない。
案B の表には「抜けた足・1回目の底・2回目の底」が無いので、その3つを使う特徴は空欄。4つの条件・2つの条件には要らない。
使い方: python check_features15.py -> round15/check_features.csv
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import features as FT
from analyze import apply, tally
from check import FOUR, TWO

OUT = FT.OUT
F = FT.F
bars = F.all_bars(F.params())
eye = pd.read_csv(OUT / "eye_check.csv", encoding="utf-8-sig")
old = pd.read_csv(OUT / "features.csv", encoding="utf-8-sig")
old_keys = set(zip(old.ladder, old.time_utc, old.side))
rows = []
for x in eye.itertuples():
    side = "long" if x.side == "買い" else "short"
    if x.method == "A":
        s = pd.read_csv(OUT / f"A_scenes_{x.ladder}.csv", encoding="utf-8-sig").sort_values(["i", "side", "kind"]).drop_duplicates("scene")
    else:
        s = pd.read_csv(OUT / f"B_scenes_{x.ladder}.csv", encoding="utf-8-sig").assign(brk_i=lambda d: d.i, test1_i=-1, low2_i=-1)
    m = s[(s.side == side) & (s.time == x.decision_utc)]
    assert len(m) == 1, (x.method, x.ladder, x.picture_number, len(m))
    f = FT.features(bars, m.iloc[0], x.ladder)
    if x.method == "B":
        for k in ("break_bar_atr", "entry_from_neck_atr", "shape_height_wave_atr", "right_test_height", "left_test_height", "shape_span_bars", "span_over_leg"):
            f[k] = np.nan
    rows.append(dict(method=x.method, ladder=x.ladder, picture_number=x.picture_number, time_utc=x.decision_utc, side=side, verdict=x.verdict,
                     seen_before=(x.ladder, x.decision_utc, side) in old_keys, **f))
d = pd.DataFrame(rows)
for name, rs in (("one", FOUR[:1]), ("two", TWO), ("four", FOUR)):
    d["keep_" + name] = apply(d, rs)
d.round(4).to_csv(OUT / "check_features.csv", index=False, encoding="utf-8-sig")
print("FOUR", FOUR, "TWO", TWO)
print("seen before (same entry as a row the thresholds were fitted on):", int(d.seen_before.sum()), "of", len(d))
for label, s in (("all new judgements", d), ("A", d[d.method == "A"]), ("B", d[d.method == "B"]), ("only entries not in the fitted rows", d[~d.seen_before]),
                 ("A not fitted", d[(d.method == "A") & ~d.seen_before]), ("B not fitted", d[(d.method == "B") & ~d.seen_before])):
    print(label, len(s))
    for name in ("one", "two", "four"):
        t = tally(s, s["keep_" + name].values)
        print("  ", name, "まとも残る", t["まとも"], "おかしい落ちる", (t["おかしい"][1] - t["おかしい"][0], t["おかしい"][1]), "あやしい落ちる", (t["あやしい"][1] - t["あやしい"][0], t["あやしい"][1]))
print(d.groupby(["method", "verdict"])[["bars_ext_to_entry", "hours_ext_to_entry", "straight_range12_atr", "largest_bar_share", "depth", "mid_higher_low"]].median().round(2))
print(d[["method", "ladder", "picture_number", "verdict", "seen_before", "bars_ext_to_entry", "straight_range12_atr", "largest_bar_share", "depth", "keep_one", "keep_two", "keep_four"]].round(2).to_string(index=False))
