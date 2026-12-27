"""先を見ていないかの試験。4つの判断の時から後を作り物に替え(その日のうちに6円動く)、study の深さ・大きさ・K27 の計算をそのまま動かして全部の列を比べる。
使い方: python lookahead.py studyの出力 作業フォルダ(count.py の後)"""
from part import *
G, TMP = Path(sys.argv[1]), Path(sys.argv[2]); sys.path.insert(0, str(DW / "code")); import data as D, mainline as ML, mainline2 as M2, signs as SG_
real = D.read_m1("USDJPY"); mk = D.Market(m1=real); got = pd.read_pickle(G / "m51/mainline2_lists.pkl"); rng = np.random.default_rng(1010)
def ctx(mk): c = SG_.Ctx(); c.mk = mk; c.mem = {}; return c
def allrec(mk, r):
    m = M2.Measure(mk); x = dict(m.depth(r), **m.shape(r)); x.update(ML.Big(mk).record(r))
    for tf in ("D", "H4"): b, st = mk.bars(tf), mk.state(tf, 5)[0]; x["dir_" + tf] = int(st[int(np.searchsorted(b.end, mk.bars(r.ladder.split(">")[1]).end[int(r.i)], side="right")) - 1])
    if r.etype == "break": x["signs"] = ML.sign_count(ctx(mk), r, r.source)
    return x
for lad, name in (("H4>M15", ML.METHODS[0]), ("H1>M15", ML.METHODS[3]), ("M15>M5", ML.METHODS[2]), ("M5>M1", ML.METHODS[0])):
    y = ML.main_line(got[name]); y = y[(y.ladder == lad) & (y.etype == "break") & (y.time.astype(str) > "2022-10")]; h = pd.to_datetime(y.time).dt.hour; y = y[(h >= 3) & (h <= 18)]; r = y.iloc[int(rng.integers(len(y)))]; r = next(pd.DataFrame([r]).itertuples()); T = pd.Timestamp(r.time); w = real.copy(); k = (w.t >= T).values; n_ = int(k.sum()); c0 = w.c.values[~k][-1]; s = 1 if rng.random() < .5 else -1
    c = c0 + s * np.r_[np.linspace(0, 6, min(300, n_)), np.full(max(0, n_ - 300), 6.)] + np.cumsum(rng.normal(0, .004, n_)); o = np.r_[c0, c[:-1]]
    for nm, v in (("o", o), ("c", c), ("h", np.maximum(o, c) + .01), ("l", np.minimum(o, c) - .01), ("ac", c + .01)): w.loc[k, nm] = v
    a, b = allrec(mk, r), allrec(D.Market(m1=w), r); print(lad, name, r.side, T, "違う列", [q for q in a if not (a[q] == b[q] or (a[q] != a[q] and b[q] != b[q]))] or 0, "/", len(a), {q: round(a[q], 3) for q in ("depth_wick", "depth_close_htf", "depth_close_entry", "shape_ratio")})
