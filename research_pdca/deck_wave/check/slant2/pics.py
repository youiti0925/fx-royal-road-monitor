"""新しい絵(tri05〜08・both04)のくじを引き直し、行と足に照らす。くじの関数だけ study の pics63 を使う。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True; H = Path(__file__).resolve(); [sys.path.insert(0, str(p)) for p in (H.parents[2] / "page", H.parents[2] / "code", H.parents[1] / "slant")]
import pics63 as P, mk as K, pandas as pd, numpy as np
D = sys.argv[1] + "/"; W = K.M.World(sys.argv[2]); SL, TS, B = P.SL, P.TS, P.B
t = TS.passed(TS.load(D + "tri")); t = t[(t.group == "A") & (t.first_plain == 1)]; conds = [((lambda r, k=k: r.kind == k), c) for k, c in (("SYM", 2), ("WEDGE", 1), ("FLAT", 1))]
for pool, seed, n0 in ((t, 75, 1), (t[t.ladder.map(SL.SIZE) == "big"], 77, 5)):
    for n, r in enumerate(P.draw(conds, pool, seed, lambda r: (r.side, r.opp)), n0):
        ht, lt = r.ladder.split(">"); s = 1 if r.side == "long" else -1; L = K.R.flip(W.F[lt], s); q = [int(r[f"q_{x}"]) for x in ("h1", "h2", "l1", "l2")]; b, e = int(r.brk_i), int(r.i); g = (L.h[q[1]] - L.h[q[0]]) / (q[1] - q[0]); U = lambda i: L.h[q[0]] + g * (i - q[0]); k = (L.l[q[3]] - L.l[q[2]]) / (q[3] - q[2]); Dn = lambda i: L.l[q[2]] + k * (i - q[2]); i = np.arange(q[0], b)
        fl = min(Dn(b), L.l[q[3]:b + 1].min()); S = K.Side(W, ht, lt, s); top = S.pull_start(b)
        print(f"tri{n:02d}", r.ladder, r.kind, r.side, r.time, r.etype, "| 抜け(ATR)", round((L.c[b] - U(b)) / L.a[b], 2), "次の足が続く", bool(L.c[b + 1] > L.c[b] and L.c[b + 1] > L.o[b + 1]), "前に越えた終値", int((L.c[i] > U(i)).sum()), "| 入る=終値", abs(L.c[e] - s * r.entry) < 2e-5, "損切り", abs(s * r.stop - (fl - .5 * L.a[e])) < 2e-5, "利確", abs(s * r.target - L.h[top]) < 2e-5, "2倍以上", round((L.h[top] - L.c[e]) / (L.c[e] - fl + .5 * L.a[e]), 3), "| 端の間", r.sep_touches_broken, r.sep_touches_other, "抜けまで", r.sep_to_break_broken, r.sep_to_break_other, "| 戻りの触れ(ATR)", round((L.l[e] - U(e)) / L.a[e], 2) if r.etype == "return" else "-")
d = B.load(D + "both"); d = d[d.kind.isin(B.TRIANGLES)]; key = lambda r: (r.ladder, r.time); a = P.draw([((lambda r: SL.SIZE[r.ladder] == "big"), 2), ((lambda r: SL.SIZE[r.ladder] == "small"), 2)], d, 76, key); used = {key(r) for r in a[:3]}
r = P.draw([(lambda r: key(r) not in used, 1)], d[(d.first_plain == 1) & (d.ladder.map(SL.SIZE) == "small")], 76, key)[0]; lt = r.ladder.split(">")[1]; m = K.scenes(W, lt); x = m[m.time == r.time].iloc[0]; hh = x.high - x.low
print("both04", r.ladder, r.kind, r.time, "形", x.kind == r.kind, "first", r.first_plain, x.first_plain, "線", abs(x.upper - r.upper) < 1e-6, abs(x.lower - r.lower) < 1e-6, "予約・損切り・利確", [bool(abs(u - v) < 2e-5) for u, v in ((x.upper + .3 * x.a, r.atr03_buy_trigger), (x.lower - .3 * x.a, r.atr03_sell_trigger), (x.lower, r.atr03_buy_stop_opp), (x.upper, r.atr03_sell_stop_opp), (x.upper + .3 * x.a + hh, r.atr03_buy_target_opp_height), (x.lower - .3 * x.a - hh, r.atr03_sell_target_opp_height))], "触れ", r.sep_up, r.sep_down)
