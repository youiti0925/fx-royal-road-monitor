"""先を見ていないかの試験と、残りの数。使い方: python last.py 作業フォルダ(dirs.py の後)"""
from part import *
TMP = Path(sys.argv[1]); X = pickle.load(open(TMP / "x.pkl", "rb")); S_ = ("元", "斜め", "near", "long2"); g = lambda ls: pd.concat([X[k, l] for l in ls for k in S_])
b = g(LADS[:2]); m = b[b.D != -1]
for f, ls in FR.items():
    d = g(ls); d = d.sort_values("time", kind="stable").drop_duplicates(["side", "time"]); q = d[d.D != -1]; print(f, "日足が逆でない入り", len(q), "のうち4時間が逆", int((q.H4 == -1).sum()), f"{(q.H4 == -1).mean():.0%}", "| 週足が逆", f"{(q.W == -1).mean():.0%}")
cut = "2022-09-03"; z = b[b.time >= cut]; wk = (pd.Timestamp("2025-07-01") - pd.Timestamp(cut)).days / 7; k = z[(z.D == 1) & (z.W == 1)]; print("週足が決まってから(約%d週) 日足と週足が同じ" % wk, linked(k.drop_duplicates(["side", "time"])), round(linked(k.drop_duplicates(["side", "time"])) / wk, 2), "/週 今のまま", round(linked(z.sort_values("time", kind="stable").drop_duplicates(["side", "time"])) / wk, 2))
d = pd.concat([X["元", l] for l in LADS[:2]]).drop_duplicates(["side", "time"]); print("波の長さが上の足2本以下", round((d.legbars <= 2).mean(), 3), "真ん中", d.legbars.median(), "| 終値の深さ >.786", round((d.now > .786).mean(), 3)); x = np.abs(d.leg_end - d.target) > 1e-6; print("利確が波の端と違う入り", int(x.sum()), f"{x.mean():.0%}", "その深さ 真ん中", round(d[x].depth.median(), 2), "同じ入り", round(d[~x].depth.median(), 2))
z = pd.concat([X["long2", l] for l in LADS[:2]]).sort_values(["time", "lad"], kind="stable").drop_duplicates(["side", "time"]); print("long2 両側 機会(1時間の組を先に並べる)", len(z.drop_duplicates(["side", "opp"])))
# 先を見る試験: 判断の時から後を作り物に。作った側の record をそのまま動かす
sys.path.insert(0, str(DW / "code")); import data as D, against as A
real = D.read_m1("USDJPY"); fr = A.Frames(D.Market(m1=real)); rng = np.random.default_rng(909)
for lad, sg in (("H4-M15", "元"), ("H1-M15", "long2"), ("H1-M5", "near"), ("M15-M1", "元")):
    y = X[sg, lad]; y = y[(pd.to_datetime(y.time).dt.hour >= 6) & (pd.to_datetime(y.time).dt.hour <= 18) & (y.time > "2022-10")]; r = y.iloc[int(rng.integers(len(y)))]; T = pd.Timestamp(r.time); w = real.copy(); k = (w.t >= T).values; c0 = w.c.values[~k][-1]; n_ = int(k.sum()); s = 1 if rng.random() < .5 else -1
    c = c0 + s * np.r_[np.linspace(0, 6, min(300, n_)), np.full(max(0, n_ - 300), 6.)] + np.cumsum(rng.normal(0, .004, n_)); o = np.r_[c0, c[:-1]]
    for nm, v in (("o", o), ("c", c), ("h", np.maximum(o, c) + .01), ("l", np.minimum(o, c) - .01), ("ac", c + .01)): w.loc[k, nm] = v       # その日のうちに6円動かす
    f2 = A.Frames(D.Market(m1=w)); row = type("R", (), dict(ladder=lad.replace("-", ">"), side=r.side, i=int(r.i))); a, e = A.record(fr, row), A.record(f2, row); diff = [q for q in a if not (a[q] == e[q] or (a[q] != a[q] and e[q] != e[q]))]; bd, st = f2.get("D")[:2]; n0 = int(np.searchsorted(bd.end, np.datetime64(T), side="right"))
    print(lad, sg, r.side, T, "違う列", diff or 0, len(a), "列中 | 最後に使った日足の終わり", pd.Timestamp(bd.end[n0 - 1]), "| 6円動かした後、その日の足の向き", int(st[n0]), "本物", int(fr.get("D")[1][n0]), "記録が使う向き", int(st[n0 - 1]))
