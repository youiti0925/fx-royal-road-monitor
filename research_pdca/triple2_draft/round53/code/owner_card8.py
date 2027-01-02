"""53回目: 所有者が ○ とした24の形が新しい決まりで失われないか、round45 の8番(Bc)がどうなるか。判断の足まで。成績は計算しない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[2]
sys.path.insert(0, str(RESEARCH / "small_wave/code"))
import numpy as np, pandas as pd
import candidates as C, data, rules, structure as S, values as V

OUT = HERE.parent
bars = data.load_bars()
M5 = bars["M5"].reset_index(drop=True)
o = pd.read_csv(RESEARCH / "triple2_draft/round42/owner24_points.csv")
assert len(o) == 24
D = {s: C.Side(M5, s) for s in (1, -1)}
brk_w, res = V.num("A17"), []
for r in o.itertuples():
    s = 1 if r.side == "long" else -1
    d = D[s]
    t = int(np.searchsorted(M5.end.values, np.datetime64(pd.Timestamp(r.time))))
    assert pd.Timestamp(M5.end.iat[t]) == pd.Timestamp(r.time)
    off = t - r.brk
    pts = [int(x) + off for x in r.pts.split(";")]
    necks = [int(float(x)) + off for x in str(r.necks).split(";")]
    fits = all(i in set(d.sl) for i in pts) and all(i in set(d.sh) for i in necks)
    if r.form == "hs":
        n1, n2 = necks
        line = lambda i: d.h[n1] + (d.h[n2] - d.h[n1]) / (n2 - n1) * (i - n1)
        k = np.arange(pts[-1] + 1, t)
    else:
        lv = max(d.h[n] for n in necks)
        line = lambda i: lv + 0 * i
        k = np.arange(pts[-1] + 1, t)
    over = k[d.c[k] >= line(k) + brk_w * d.a[k]]
    valid = C.valid_breaks(d, over, t)
    bc = np.array([], int)
    if r.form != "hs":
        x = np.arange(pts[0], pts[-1] + 1)
        x = x[~np.isin(x, necks)]
        bc = x[d.c[x] > d.h[max(necks, key=lambda n: d.h[n])] + brk_w * d.a[x]]
    last = pts[-1]
    ref = last
    stop = d.l[ref] - V.num("A18") * d.a[t]
    res.append(dict(number=r.number, form=r.form, side=r.side, points_match=fits, earlier_close_breaks=len(over), earlier_valid_breaks=len(valid),
                    bc_close=bool(len(bc)), bc_valid=bool(len(C.valid_breaks(d, bc, t))),
                    stop_traded_old=bool((d.l[ref + 1:t + 1] <= stop).any()), stop_traded_new=bool(C.stop_traded(d, ref, t, stop))))
res = pd.DataFrame(res)
res.to_csv(OUT / "owner24_check.csv", index=False, encoding="utf-8-sig")
print(res.to_string(index=False))
print(res[["points_match", "earlier_close_breaks", "earlier_valid_breaks", "bc_close", "bc_valid", "stop_traded_old", "stop_traded_new"]].astype(bool).sum())

# round45 の8番: 2022-04-14 08:15 の戻りの買い(C2、15分足→5分足)
ctx = rules.Ctx(bars)
import run
for name in C.ladders():
    if C.ladders()[name][1] != "M5":
        continue
    pairs = {}
    rows = run.candidates_of(bars, name, pairs)
    pairs.setdefault(name, C.Pair(bars, name))
    P = pairs[name]
    for r in rows:
        if r["time"] == "2022-04-14 08:15:00" and r["form"] == "C2" and r["side"] == "long":
            Dd = P.D[r["s"]]
            out = {}
            for mode in ("close", "valid"):
                V.V["A129"] = mode
                out[mode] = (rules.neck_broken_before(Dd, r), rules.judge(ctx, P, r))
            V.V["A129"] = "valid"
            first, lastp = rules.second_bottom(Dd, r), r["low_i"]
            x = np.arange(first, lastp + 1); x = x[x != r["a1"]]
            over = x[Dd.c[x] > Dd.h[r["a1"]] + brk_w * Dd.a[x]]
            print(name, r["etype"], "Bc / judge:", out, "首を越えた終値の足", [(str(M5.end.iat[i]), C.continued(Dd, int(i))) for i in over],
                  "高値と首の差(ATR)", round(float((Dd.h[first:lastp + 1].max() - Dd.h[r["a1"]]) / Dd.a[r["i"]]), 2))
