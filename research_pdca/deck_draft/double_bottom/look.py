"""AI の決まり2つ(一番安い所を含む・後の底は左右3本の谷)を外して増えた入りを、乱数61で6つ描く。右端は判断の足まで。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Unifont-JP'
import pandas as pd
from total import HERE, WEEKS, Z, clean

mk = Z.Market()
got = {}
for name, p in (("今", {}), ("2つ外す", dict(atlow=0, rswing=0))):
    d = clean(mk, Z.find(mk, Z.MAIN, p))
    got[name] = d[d.rr_top >= 2].drop_duplicates(["side", "time", "entry", "stop"])
a, b = got["今"], got["2つ外す"]
for lab, x in (("4時間→15分", b[b.ladder == "H4>M15"]), ("合わせて", b)):
    db = x[x.pattern == "DB"]
    print(lab, len(x), Z.opportunities(x), round(Z.opportunities(x) / WEEKS, 2), "二番底", len(db), Z.opportunities(db))
old = set(zip(a.side, a.time, a.pattern))
new = b[[k not in old for k in zip(b.side, b.time, b.pattern)]]
print("増えた", len(new), "無くなった", len(set(zip(a.side, a.time, a.pattern)) - set(zip(b.side, b.time, b.pattern))))
pick = new.sample(6, random_state=61).sort_values("time")
L, H = mk.bars("M15"), mk.bars("H4")
fig, axes = plt.subplots(6, 1, figsize=(11, 30))
for ax, (_, r) in zip(axes, pick.iterrows()):
    lo = max(0, r.top_i - 160)
    x = range(lo, r.i + 1)
    ax.vlines(x, L.l[lo:r.i + 1], L.h[lo:r.i + 1], color="#999", lw=1.5)
    names = [k for k in ("p_A", "p_N", "p_Hd", "p_N2", "p_R") if k in r and r[k] == r[k]]
    up = r.side == "long"
    ii = [r.top_i] + [int(r[k]) for k in names]
    yy = [(L.h if (k in ("top", "p_N", "p_N2")) == up else L.l)[i] for k, i in zip(["top"] + names, ii)]
    ax.plot(ii + [r.i], yy + [r.entry], color="#1260CC", lw=3)
    ax.plot([r.i], [r.entry], "o", color="k", ms=12)
    ax.hlines(r.stop, r.i - 30, r.i + 12, color="r", ls="--", lw=2.5)
    ax.hlines(r.target_top, r.i - 30, r.i + 12, color="g", ls="--", lw=2.5)
    ax.set_title(f"{r.time} {r.side} {r.pattern} {r.ladder} 入り方{r.etype} rr={r.rr_top} 損={abs(r.entry-r.stop)*100:.1f}pips")
    print(r.time, r.side, r.pattern, r.ladder, r.rr_top)
fig.tight_layout()
fig.savefig(HERE / "look.png", dpi=75)
