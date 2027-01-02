import sys
sys.dont_write_bytecode = True
exec(open("null.py").read().split("# null 1/2")[0])
print("== R and sizing (real E2 s786)")
for y in (1, 2):
    x = real[real.year == y]; sd = (x.close - x.stop) * x.s / PIP; r = (x.pips / sd)
    eq = np.cumprod(1 + 0.02 * r.values); dd = 1 - eq / np.maximum.accumulate(np.r_[1, eq])[1:]
    print(f"Y{y} stop pips min {sd.min():.1f}; trades with stop<10 pips {int((sd<10).sum())}; R total {r.sum():+.2f}; without best3 R {np.sort(r)[:-3].sum():+.2f}; median win R {r[r>0].median():.2f}; worst R {r.min():+.2f}; 2% risk per trade compounding x{eq[-1]:.2f} maxDD {100*dd.max():.1f}%")
print("== paired E2 minus variant, pips per visit, bootstrap over visits (both years pooled)")
rng = np.random.default_rng(5)
for k in ("E1", "k1", "k4", "down"):
    diff = []
    for r in real.itertuples():
        v = byid[r.visit]; b = pick(v, k); q = entry_row(v, b) if b else None
        if q: diff.append(r.pips - W.one(q["time"], r.s, q["stop"], q["target"])["pips"])
    a = np.array(diff); a = a[np.isfinite(a)]
    bs = a[rng.integers(len(a), size=(20000, len(a)))].mean(1)
    print(f"{k:4s} n {len(a)} mean diff {a.mean():+.2f} pips, 95% {np.quantile(bs,.025):+.2f}..{np.quantile(bs,.975):+.2f}")
