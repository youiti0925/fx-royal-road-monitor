"""点検役の絵8枚。種 777。4つ以上の機会から 15分4・5分4(うち5つ全部を各1)。判断の足まで。"""
import random, sys
sys.dont_write_bytecode = True
import pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import own
X = pd.read_csv("own_moments.csv.gz"); m = own.load(); R = random.Random(777); k = 0
for tf, hf in ((15, 240), (5, 60)):
    d = own.agg(m, tf); y = X[(X.tf == tf)]; S = {s: own.S(d, s) for s in (1, -1)}
    a = y[y.n == 5].drop_duplicates(["side", "swing"]); b = y[y.n == 4].drop_duplicates(["side", "swing"])
    for r in [a.iloc[R.randrange(len(a))]] + [b.iloc[j] for j in R.sample(range(len(b)), 3)]:
        k += 1; s = S[int(r.side)]; i, p = int(r.i), int(r.p); L = s.line(p, i); f = min(i-70, (L[1]-5) if L else i-70); f = max(f, i-160)
        fig, (ax, bx) = plt.subplots(2, 1, figsize=(13, 8), height_ratios=(3, 1), sharex=True); t = np.arange(f, i+1); sg = int(r.side)
        for j in t:
            c = "g" if sg*s.c[j] >= sg*s.o[j] else "r"; ax.plot([j, j], [sg*s.l[j], sg*s.h[j]], c=c, lw=.8); ax.plot([j, j], [sg*s.o[j], sg*s.c[j]], c=c, lw=4)
        ax.plot(t, sg*s.e[f:i+1], c="orange", label="EMA25")
        if L: ax.axhline(sg*L[0], c="b", label="flip line"); ax.axvline(L[2], c="b", ls=":", lw=.8, label="break bar"); ax.plot(max(L[1], f), sg*L[0], "bo")
        ax.axhline(sg*(s.l[p]-.5*s.a[p]), c="r", ls="--", label="stop"); ax.plot(p, sg*s.l[p], "k*", ms=12, label="p"); ax.plot(i, sg*s.c[i], "k^" if sg > 0 else "kv", ms=10)
        ax.plot(int(r.swing), sg*s.h[int(r.swing)], "m^", label="swing"); ax.legend(loc="best")
        ax.set_title(f"{k} M{tf} {'long' if sg>0 else 'short'} {r.time} n={r.n} line={r.line} ma={r.ma} osc={r.osc} pa={r.pa} clean={r.clean}/{r.clean_brk} bullpin={r.bullpin}")
        bx.plot(t, sg*s.m[f:i+1]); bx.axhline(0, c="k", lw=.5); fig.savefig(f"charts/k{k}.png", dpi=65, bbox_inches="tight"); plt.close(fig)
