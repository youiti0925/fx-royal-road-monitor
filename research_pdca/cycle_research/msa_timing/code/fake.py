"""Are the signal spacings special? Same triggers on fake prices: each 1-minute bar flipped up/down by a coin (seed 100)."""
from common import *
import common

m = own.load(); m = m[m.t >= T0].reset_index(drop=True)
o, h, l, c = (m[k].values for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
pc = np.r_[o[0], c[:-1]]
rng = np.random.default_rng(100); s = rng.choice([1, -1], len(c))
fc = o[0] + np.cumsum(s * (c - pc))
base = np.r_[o[0], fc[:-1]]
a, b_, x, y = base + s*(o-pc), base + s*(h-pc), base + s*(l-pc), fc
f = pd.DataFrame(dict(t=m.t, o=a, h=np.maximum(b_, x), l=np.minimum(b_, x), c=y))
real = pd.DataFrame(dict(t=m.t, o=o, h=h, l=l, c=c))
rows = []
for name, d in (("real", real), ("fake", f)):
    for tf, n in FRAMES.items():
        g = d.groupby(d.t.dt.floor(f"{n}min").values).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
        b = {k: g[k].values.astype(float) for k in "ohlc"}
        for k, fn in CANDS.items():
            gap = np.concatenate([np.diff(fn(b, s_)) for s_ in (1, -1)])   # no big-wave filter here
            rows.append(dict(data=name, frame=tf, cand=k, signals=len(gap)+2, gap_median=np.median(gap), gap_cv=round(gap.std()/gap.mean(), 2),
                             gap_within_half_to_1p5_median_pct=round(100*np.mean((gap >= .5*np.median(gap)) & (gap <= 1.5*np.median(gap))))))
t = pd.DataFrame(rows)
t.to_csv(Path(__file__).resolve().parents[1] / "tables/spacing_real_vs_fake.csv", index=False)
print(t.pivot(index=["frame", "cand"], columns="data", values=["gap_median", "gap_cv", "gap_within_half_to_1p5_median_pct", "signals"]).to_string())
