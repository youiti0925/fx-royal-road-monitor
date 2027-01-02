"""python -B where.py : descriptors of PREREG.md over the existing trade lists. 「実験」, description only."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/sma_1h/code"))
import numpy as np, pandas as pd
import detect                                   # sma_1h, imported read-only

K, SEED, DRAWS, MINN = 5, 112, 1000, 5
W = detect.H1()
assert (HERE / "PREREG.md").exists()
T = pd.read_csv(ROOT / "research_pdca/sma_noflow/tables/trades.csv", parse_dates=["signal_close"])
EXPECT = {"old": [(142, 389), (158, -1448)], "G1a": [(36, -89), (35, -93)]}
for m, v in EXPECT.items():
    q = T[T.method == m]
    got = [(int((q.year == y).sum()), round(q[q.year == y].pips.sum())) for y in (1, 2)]
    assert got == v, f"STOP: {m} {got} != {v}"
    print("reproduced", m, got)
assert (pd.to_datetime(W.end[T.i]) == T.signal_close).all()


def swings(x):
    """confirmed-later fractal highs of x (index list)."""
    return [j for j in range(K, len(x) - K) if x[j] > x[j-K:j].max() and x[j] >= x[j+1:j+K+1].max()]


SW = {s: (swings(W.S[s]["h"]), swings(-W.S[s]["l"])) for s in (1, -1)}
AGE, SIGN = {}, {}
for s in (1, -1):
    sg = pd.Series(np.sign(np.r_[np.nan, np.diff(W.S[s]["s75"])])).replace(0, np.nan).ffill()
    first = pd.Series(np.where(sg != sg.shift(), np.arange(W.n), np.nan)).ffill()
    AGE[s], SIGN[s] = (np.arange(W.n) - first).to_numpy(), sg.to_numpy()


def describe(s, i):
    x = W.S[s]; h, l, c, s75 = x["h"], x["l"], x["c"], x["s75"]
    w = h[i-74:i+1]; top = w.max(); a = int(np.argmax(w[::-1]))
    hi = [j for j in SW[s][0] if j + K <= i][-2:]; lo = [j for j in SW[s][1] if j + K <= i][-2:]
    assert len(hi) == 2 and len(lo) == 2
    up = (h[hi[1]] > h[hi[0]], l[lo[1]] > l[lo[0]]); dn = (h[hi[1]] < h[hi[0]], l[lo[1]] < l[lo[0]])
    cls = "HH+HL" if all(up) else "LH+LL" if all(dn) else "mixed"
    return dict(a=a, b=float((top - c[i]) / W.a[i]), c=cls, d="yes" if (c[i-23:i+1] < s75[i-23:i+1]).any() else "no",
                e=int(AGE[s][i]), e_sign=int(SIGN[s][i]), hi=hi, lo=lo)


D = pd.concat([T[["method", "year", "i", "s", "pips", "signal_close"]],
               pd.DataFrame([describe(int(r.s), int(r.i)) for r in T.itertuples()], index=T.index)], axis=1)


def buckets(q, key):
    if key == "c": return q.c, ["HH+HL", "mixed", "LH+LL"], ""
    if key == "d": return q.d, ["no", "yes"], ""
    lo, hi = np.percentile(q[key], [100/3, 200/3])
    lab = np.where(q[key] <= lo, "low", np.where(q[key] <= hi, "mid", "high"))
    return pd.Series(lab, index=q.index), ["low", "mid", "high"], f"low<={lo:.2f} < mid <={hi:.2f} < high"


def spread(lab, pips, names):
    """max-min of (win rate, mean pips) across buckets; pips may be (draws, n)."""
    wr, mp = [], []
    for nm in names:
        m = lab == nm
        if m.sum() < MINN: continue
        wr.append((pips[..., m] > 0).mean(axis=-1)); mp.append(pips[..., m].mean(axis=-1))
    return np.ptp(np.array(wr), axis=0), np.ptp(np.array(mp), axis=0)


rows, perm = [], []
for method in ("old", "G1a"):
    q = D[D.method == method].reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    sh = np.tile(q.pips.to_numpy(), (DRAWS, 1))
    for y in (1, 2):
        ix = np.flatnonzero(q.year == y)
        sh[:, ix] = rng.permuted(sh[:, ix], axis=1)
    for key in "abcde":
        lab, names, cut = buckets(q, key)
        D.loc[D.method == method, key + "_bucket"] = lab.to_numpy()
        for period, ys in (("1", [1]), ("2", [2]), ("both", [1, 2])):
            m = q.year.isin(ys).to_numpy()
            for nm in names:
                p = q.pips[m & (lab == nm).to_numpy()]; n = len(p); w = int((p > 0).sum())
                rows.append(dict(reading=method, descriptor=key, bucket=nm, cuts=cut, year=period, trades=n, wins=w, losses=n - w,
                                 win_pct=round(100 * w / n, 1) if n else np.nan, pips=round(float(p.sum())),
                                 mean_pips=round(float(p.mean()), 1) if n else np.nan, yen=round(float(p.sum()) * 100)))
            L = lab.to_numpy()[m]
            real = spread(L, q.pips.to_numpy()[m], names); sim = spread(L, sh[:, m], names)
            perm.append(dict(reading=method, descriptor=key, year=period, spread_win_pt=round(100 * float(real[0]), 1),
                             p_win=round(float((sim[0] >= real[0] - 1e-12).mean()), 3), spread_mean_pips=round(float(real[1]), 1),
                             p_pips=round(float((sim[1] >= real[1] - 1e-9).mean()), 3)))
R, P = pd.DataFrame(rows), pd.DataFrame(perm)

ENDED = dict(a=("high", "low"), b=("high", "low"), c=("LH+LL", "HH+HL"), d=("yes", "no"), e=("high", "low"))
sup = []
for key, (bad, good) in ENDED.items():
    for method in ("old", "G1a"):
        for y in ("1", "2"):
            z = R[(R.reading == method) & (R.descriptor == key) & (R.year == y)].set_index("bucket")
            x, g = z.loc[bad], z.loc[good]
            sup.append(dict(descriptor=key, reading=method, year=y, ended_trades=int(x.trades), ended_win=x.win_pct, ended_mean=x.mean_pips,
                            other_trades=int(g.trades), other_win=g.win_pct, other_mean=g.mean_pips,
                            ended_worse=bool(x.win_pct < g.win_pct and x.mean_pips < g.mean_pips),
                            ended_better=bool(x.win_pct > g.win_pct and x.mean_pips > g.mean_pips)))
U = pd.DataFrame(sup)

pic = pd.read_csv(ROOT / "research_pdca/sma_noflow/tables/picture_trades.csv", parse_dates=["signal_close_jst"])
pic = pic[pic.pic.str.contains("kept")]
o = D[D.method == "old"].assign(signal_close_jst=D.signal_close + pd.Timedelta("9h"))
pic = pic[["pic", "signal_close_jst"]].merge(o[["signal_close_jst", "s", "pips", "a", "a_bucket", "b", "b_bucket", "c", "d", "e", "e_bucket", "e_sign"]], on="signal_close_jst")
assert len(pic) == 8

tab = HERE / "tables"
if __name__ == "__main__":
    R.to_csv(tab / "buckets.csv", index=False); P.to_csv(tab / "permutation.csv", index=False)
    U.to_csv(tab / "ended_vs_other.csv", index=False); pic.to_csv(tab / "eight_pictures.csv", index=False)
    D.drop(columns=["hi", "lo"]).to_csv(tab / "trades_described.csv", index=False)
    pd.set_option("display.width", 250)
    for df in (R.drop(columns=["yen", "cuts"]), R[["reading", "descriptor", "cuts"]].drop_duplicates(), P, U, pic):
        print(df.to_string(index=False))
    print("e_sign against trade:", D.groupby("method").e_sign.apply(lambda v: int((v < 0).sum())).to_dict())
