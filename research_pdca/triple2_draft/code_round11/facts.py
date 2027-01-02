"""round11 点検: 場面の表(round9/round10 の csv)から、判断の時までに分かる事実だけを数える。
勝ち負け・判断の足より後の値動きは計算しない。使い方: python facts.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parents[1]
BARS = pd.read_pickle("/tmp/claude-0/s/297670254253/scratchpad/r11/full_cache/all.pkl")   # cut_m1.py full が元の csv から作った足
TF = {"L0": ("H4", "M15"), "L1": ("H1", "M5"), "L3": ("M15", "M1")}
MIN = {"M15": 15, "M5": 5, "M1": 1}
rows = []
for name, (wave, entry) in TF.items():
    s = pd.read_csv(D / f"round10/scenes_{name}.csv", encoding="utf-8-sig")
    e = BARS[entry]
    first = s.drop_duplicates("scene")                       # 場面の1つ目の入り
    a = s[s.kind == "A"]
    b = s[s.kind == "B"]
    bars_to_entry = first.i - first.low_i
    body = (e.c.values[a.i] - e.o.values[a.i]) * np.where(a.side == "long", 1, -1) / e.atr.values[a.i]
    # 波の始点が「250本前まで」の窓の端(端から240本以上前) = 探す長さで切れた所かもしれない
    at_edge = (first.wave_end_h4 - first.wave_start_h4) >= 240
    w = BARS[wave]
    hi, lo = w.h.values, w.l.values
    # 始点の前30本の中に、始点より外の値段がある(= 波はもっと前から続いていて、始点は本当の山谷ではない)
    longer = np.array([bool(i > 0 and ((lo[max(0, i - 30):i].min() < lo[i]) if sd == "long" else (hi[max(0, i - 30):i].max() > hi[i])))
                       for i, sd in zip(first.wave_start_h4, first.side)])
    rows.append(dict(
        ladder=name, scenes=len(first), entries=len(s),
        first_entry_within_10_bars_of_extreme=int((bars_to_entry <= 10).sum()),
        first_entry_within_20_bars=int((bars_to_entry <= 20).sum()),
        median_bars_extreme_to_entry=float(bars_to_entry.median()),
        median_minutes=float(bars_to_entry.median() * MIN[entry]),
        B_entries=len(b), B_within_2_bars_of_break=int(((b.i - b.brk_i) <= 2).sum()),
        B_within_4_bars=int(((b.i - b.brk_i) <= 4).sum()),
        A_entries=len(a), A_bar_body_over_2atr=int((body > 2).sum()), A_bar_body_over_1_5atr=int((body > 1.5).sum()),
        depth_under_40pct=int((first.retrace < 0.40).sum()), depth_over_70pct=int((first.retrace > 0.70).sum()),
        depth_in_50_62=int(first.retrace.between(0.5, 0.618).sum()),
        wave_start_at_window_edge=int(at_edge.sum()), wave_start_price_beyond_just_before=int(longer.sum()),
        both=int((at_edge.values & longer).sum()),
        target_over_5x_stop=int((first.rr1 > 5).sum()), spike_flag=int(first.spike.sum()),
        shape_single=int((first["shape"] == "1回で反転").sum())))
t = pd.DataFrame(rows).set_index("ladder").T
print(t.to_string())
t.to_csv(D / "round11/facts.csv", encoding="utf-8-sig")
r9 = pd.read_csv(D / "round9/scenes.csv", encoding="utf-8-sig")
g = r9.groupby("scene")
both = [int(k) for k, x in g if set(x.kind) == {"A", "B"} and x.brk_i.nunique() == 1]
print("round9: A と B が同じ抜けから出た場面(絵に A の後の足が写る)", len(both), both)
print(r9[r9.scene.isin(both)].groupby("scene").i.agg(lambda x: x.max() - x.min()).to_dict())
f0 = pd.read_csv(D / "round10/scenes_L0.csv", encoding="utf-8-sig").drop_duplicates("scene")
print(f0[["scene", "side", "time", "wave_start_h4", "wave_end_h4", "wave_start", "wave_end", "retrace"]][(f0.wave_end_h4 - f0.wave_start_h4) >= 240].to_string())
