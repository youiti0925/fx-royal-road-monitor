"""「0」は作りのせいか。三角の辺を隣り合う山だけでなく、直近6つの山(谷)のどの2つでも引けるようにして、間の触れを数える。
提案ではなく試し。ほかの決まり(縮み・抜け・終値が前に越えない・利益2倍)は同じ。"""
import sys
from touch2 import *
print("## 試し: 辺を離れた山どうしでも引く(15分と5分で入る)")
for name, lads, big in (("大2組", (("H4", "M15"), ("H1", "M15")), 1), ("小5分2組", (("H1", "M5"), ("M15", "M5")), 0)):
    out = []
    for ht, lt in lads:
        for s in (1, -1):
            S = Side(W, ht, lt, s); L = S.L; h, l, c, o, a = L.h, L.l, L.c, L.o, L.a; go = np.r_[(c[1:] > c[:-1]) & (c[1:] > o[1:]), False]
            for b in np.nonzero(go & (L.t >= START) & (S.st[S.J] == 1))[0].tolist():
                P, Q = [ps[max(0, i - 6):i].tolist() for ps, i in ((S.ph, int(np.searchsorted(S.ph, b - 4, side="right"))), (S.pl, int(np.searchsorted(S.pl, b - 4, side="right"))))]; up = []
                for i, x1 in enumerate(P):
                    for x2 in P[i + 1:]:
                        g = (h[x2] - h[x1]) / (x2 - x1); U = lambda k: h[x1] + g * (k - x1)
                        if c[b] > U(b) + .3 * a[b] and c[b - 1] <= U(b - 1) + .3 * a[b - 1] and not (c[x1:b] > U(np.arange(x1, b))).any(): up.append((x1, x2))
                for x1, x2 in up:
                    for i, y1 in enumerate(Q):
                        for y2 in Q[i + 1:]:
                            if not (x1 < y2 and y1 < x2): continue
                            z = shape(L, (x1, x2, y1, y2), a[b])
                            if not z or z[0] in ("", "FLAT_TOP"): continue
                            k, U, D, s0, xe = z; j = np.arange(s0, b)
                            if U(b) <= D(b) or b - xe > xe - s0 or (c[j] > U(j) + .3 * a[j]).any() or (c[j] < D(j) - .3 * a[j]).any(): continue
                            top = S.pull_start(b); e = b + 1
                            if top < 0 or e <= top: continue
                            r = S.finish(e, min(D(b), l[y2:b + 1].min()), top, dict(tb=sep(h, a, x1, x2, h[x1], h[x2], .6), to=sep(-l, a, y1, y2, -l[y1], -l[y2], .6), db=x2 - x1, do=y2 - y1, near=P.index(x2) - P.index(x1) == 1 and Q.index(y2) - Q.index(y1) == 1))
                            if r and r["ok"] and r["rr"] >= 2: out.append(r)
    d = pd.DataFrame(out); n = 177 if big else 873; print(name)
    for t, m in (("全部", d.db > 0), ("隣り合う山・谷だけ", d.near), ("間で2回以上 抜けた側", d.tb >= 2), ("間で2回以上 両側", (d.tb >= 2) & (d.to >= 2)), ("M039 の通り: 20本以上+2回以上 抜けた側", (d.tb >= 2) & (d.db >= 20)), ("M039 の通り: 両側", (d.tb >= 2) & (d.db >= 20) & (d.to >= 2) & (d.do >= 20))):
        x = d[m]; k = len(x.drop_duplicates(["side", "opp"])); print("  ", t, "入り", len(x.drop_duplicates(["side", "time"])), "場面", k, "=", round(k / n, 3))
