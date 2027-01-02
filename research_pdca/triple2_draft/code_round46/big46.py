"""大きい波(big_wave/code/finder.py、読むだけ)に同じ2つの間違いがあるか。round43/entries_sell_as_buy.csv の入り。 python big46.py"""
import os, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
os.environ["TRIPLE2_CACHE"] = "/tmp/claude-0/s/297670254253/scratchpad/r46/bigcache"
sys.path.insert(0, str(ROOT.parent / "big_wave/code"))
import numpy as np, pandas as pd
import finder as F
P = F.Params()
assert str(P.start) >= "2022" and pd.Timestamp(P.end) <= pd.Timestamp("2025-07-01")
bars = F.load_bars(P)
ctx = F.context(P, bars)
ev = F.pattern_rows(P, bars, ctx)
ix = F.build_index(bars, ctx[1])
X = {"long": F._Side(P, bars, ctx, ix, 1), "short": F._Side(P, bars, ctx, ix, -1)}
e = pd.read_csv(ROOT / "round43/entries_sell_as_buy.csv", encoding="utf-8-sig")

def look(r):
    s = X[r.side]
    h, l, c, a = s.h, s.l, s.c, s.a
    p1, n1, n2, p2 = int(r.test1_i), int(r.neck1_i), int(r.neck_i), int(r.right_i)
    if r.form == "hs":
        own = bool(h[n1] > l[p1] and h[n2] > l[p2])
        other = bool(h[n1] > l[p2] and h[n2] > l[p1])
        return dict(own_ok=own, A=not other, B=False, Bc=False, excess_atr=0.0)
    lo, hi = min(p1, p2), max(p1, p2)
    top = h[lo:hi + 1].max()
    x = np.arange(lo, hi + 1)
    return dict(own_ok=True, A=False, B=bool(top > h[n2] + 1e-9), Bc=bool((c[x] > h[n2] + F.BRK * a[x]).any()), excess_atr=round(float(max(0, top - h[n2]) / a[r.i]), 2))

ev = pd.concat([ev, pd.DataFrame([look(r) for r in ev.itertuples()], index=ev.index)], axis=1)
print("finder の形の行(絞る前)", len(ev), ev.groupby("form").size().to_dict(), "A", int(ev.A.sum()), "自分の肩の外", int((~ev.own_ok).sum()), "B", int(ev.B.sum()), "Bc", int(ev.Bc.sum()))
out = []
for r in e.itertuples():
    if r.kind not in ("A", "B"):
        continue
    # 抜け(A)は run.py が次の足へ動かすので、押しと形の中心で合わせ、入りの時刻以前の一番新しい行を取る
    m = ev[(ev.side == r.side) & (ev.kind == r.kind) & (ev.end_i == r.end_i) & (ev.low_i == r.low_i) & (ev.time <= r.time)]
    assert len(m), (r.entry_no, r.kind)
    m = m.sort_values("time").iloc[-1]
    assert pd.Timestamp(r.time) - pd.Timestamp(m.time) <= pd.Timedelta(minutes=10), (r.entry_no, m.time, r.time)
    out.append(dict(entry_no=r.entry_no, side=r.side, time=r.time, kind=r.kind, form=m.form, A=bool(m.A), B=bool(m.B), own_shoulder_ok=bool(m.own_ok), excess_atr=m.excess_atr))
d = pd.DataFrame(out)
d.to_csv(ROOT / "round46/big_wave_check.csv", index=False, encoding="utf-8-sig")
print("round43 の入り", len(e), "二番底・三尊の形", len(d), "旗・三角など", int(e.kind.isin(["S", "T"]).sum()))
print(d.to_string(index=False))
