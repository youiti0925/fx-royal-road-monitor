"""確かめ: (1) 34回目の作り直し(27 と 74) (2) 波の書き写しが33回目の大きい版(4時間足の波・15分足)と同じ値になるか。  python repro36.py"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import lib36 as L

Q = L.Q
L.G.HI = 0.618
rows = []
D = {n: pd.read_pickle(Q.SCR / f"rows_{n}.pkl") for n in ("S1", "S6", "S4")}
for label, lads, name in (("34回目 5分・15分足(4時間足同じ向き)", ("S1", "S6"), "scenes_main_4hsame_wave"),
                          ("34回目 1分足(4時間足同じ向き)", ("S4",), "scenes_m1_4hsame_wave")):
    d = Q.select(D, lads, "wave", dict(h4same=True, lines="all"), True, True)
    old = pd.read_csv(L.ROOT / f"round34/{name}.csv", encoding="utf-8-sig")
    same = len(d) == len(old) and list(d.time) == list(old.time) and np.allclose(d.entry, old.entry)
    rows.append(dict(what=label, expected=len(old), got=len(d), same_rows=same, independent=L.independent(d),
                     dup_same_bar=int(len(d) - len(d.drop_duplicates(["time", "side"])))))
# 33回目の波
P, bars = L.Z.load()
wd = bars["H4"].reset_index(drop=True)
st, ext = L.push_states(wd, 5, L.low_first(wd, bars["M1"], 5))
m = bars["M15"]
ev = pd.read_csv(L.ROOT / "round33/entries.csv", encoding="utf-8-sig")
W = {}
for s in (1, -1):
    d, e = L.R.mirror(wd, s), L.R.mirror(m, s)
    w = L.Wave(d, st == ("up" if s > 0 else "down"), ext, m.t.values, m.end.values, e.h.values, e.l.values)
    W[s] = {x[0]: x for x in w.walk()}
ok = 0
for r in ev.itertuples():
    s = 1 if r.side == "long" else -1
    x = W[s].get(int(r.i))
    good = x is not None and abs(s * x[7] - r.wave_start) < 0.002 and abs(s * x[8] - r.wave_end) < 0.002
    ok += good
    if not good:
        print(r.side, r.time, r.wave_start, r.wave_end, None if x is None else (s * x[7], s * x[8]))
rows.append(dict(what="33回目の大きい版の波の始まりと端が同じ", expected=len(ev), got=int(ok), same_rows=ok == len(ev)))
o = pd.DataFrame(rows)
L.OUT.mkdir(parents=True, exist_ok=True)
o.to_csv(L.OUT / "reproduce.csv", index=False, encoding="utf-8-sig")
print(o.to_string(index=False))
