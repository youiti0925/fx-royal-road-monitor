"""点検役: (1) adj の先読みの大きさ (2) データの抜けをまたぐ場面 。勝ち負けは計算しない。python extra.py <段>"""
import sys, time
from pathlib import Path
sys.dont_write_bytecode = True
REPO = Path("/home/user/fx-royal-road-monitor")
sys.path.insert(0, str(REPO / "research_pdca/triple2_draft/code_round22"))
import numpy as np, pandas as pd
import entry22 as E
name = sys.argv[1]
t0 = time.time()
P = E.F.params(); bars = E.F.all_bars(P)
Ld = E.Ladder(P, bars, name)
base = Ld.build("z38")
ref = pd.read_csv(E.OUT / f"scenes_{name}.csv", encoding="utf-8-sig")
out = []
for v, d in base.items():
    r = ref[ref.variant == v]
    same = len(d) == len(r) and (d.time.values == r.time.values).all() if len(d) else len(r) == 0
    out.append(dict(ladder=name, variant=v, rows=len(d), same_as_csv=bool(same)))
# (1) 次の足との間のすきまを見ない版(後ろだけを見る)
for s in (1, -1):
    D = Ld.D[s]
    gap = np.r_[False, np.diff(D.times) > np.timedelta64(3, "h")]
    D.adj = gap
alt = Ld.build("z38")
for o in out:
    v = o["variant"]
    a, b = base[v], alt[v]
    ka = set(zip(a.time, a.side)) if len(a) else set(); kb = set(zip(b.time, b.side)) if len(b) else set()
    o.update(rows_backward_only=len(b), added=len(kb - ka), removed=len(ka - kb))
# (2) 波の始まりから判断の足までに、3日を超える足の抜けがある場面
tb = bars[E.LADDERS[name][1]].t.values
for o in out:
    d = base[o["variant"]]
    n = 0
    for r in d.itertuples():
        g = np.diff(tb[r.start_i:r.i + 1])
        n += bool(len(g) and g.max() > np.timedelta64(72, "h"))
    o["span_gap_over_3days"] = n
pd.DataFrame(out).to_csv(f"/tmp/claude-0/s/297670254253/scratchpad/chk22/extra_{name}.csv", index=False)
print(pd.DataFrame(out).to_string(), round(time.time() - t0))
if name == "S1":
    m = bars["M1"].t.values; g = np.diff(m); i = np.nonzero(g > np.timedelta64(72, "h"))[0]
    print("M1 gaps >72h:", [(str(m[k])[:16], str(m[k + 1])[:16]) for k in i])
