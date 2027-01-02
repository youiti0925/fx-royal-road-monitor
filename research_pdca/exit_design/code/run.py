"""python -B run.py  (rules: ../PLAN.md). Entry = zone_year2/check/own.py, unchanged. Data < 2024-02-01."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own
from own import PIP

DELAY, EXTRA, DRAWS = 1, 0.5, 1000
STOPS, TARGETS = ("S1", "S2", "S3", "S4"), ("T1", "T2", "T3", "T4", "T5")
CELLS = [(s, t) for s in STOPS for t in TARGETS]
D = own.Data(own.load())
assert D.m.t.max() < pd.Timestamp("2024-02-01")
vis = own.all_visits(D)
W = own.Walk(D)
byid = {id(v): v for v in vis}
N = len(D.t)

# per side, everything in "buy" form (price * s)
SIDE = {}
for s in (1, -1):
    inn, out = (W.ask, W.bid) if s > 0 else (W.bid, W.ask)
    o, h, l, c = out
    x = dict(fill=s * inn[0], o=s * o, h=s * (h if s > 0 else l), l=s * (l if s > 0 else h), c=s * c)
    B = own.mirror(D.B["M15"], s); lo = B["l"]
    sw = [p for p in range(2, len(lo) - 2) if lo[p] < lo[p-2:p].min() and lo[p] <= lo[p+1:p+3].min()]
    upd = np.full(N, -np.inf)
    for p in sw:
        i = int(np.searchsorted(D.t, B["end"][p+2]))
        if i < N: upd[i] = max(upd[i], lo[p] - 0.5 * B["a"][p+2])
    x.update(B=B, sw=np.array(sw), upd=upd)
    SIDE[s] = x

def stops(v, b):
    """Stop levels (buy form) known at the close of bar b."""
    s, u = v["s"], b["u"]; X = SIDE[s]; B = X["B"]; atr = B["a"][u]; C = B["c"][u]
    q = own.entry_row(v, b)
    sw = X["sw"][:np.searchsorted(X["sw"], u - 2, side="right")]
    k = len(sw) - 1
    while B["l"][sw[k]] >= C: k -= 1
    return q, dict(S1=s * q["stop"], S2=B["l"][v["u"]:u+1].min() - 0.5 * atr,
                   S3=B["l"][u] - 0.5 * atr, S4=B["l"][sw[k]] - 0.5 * atr)

def first(i, fn):
    """First index >= i where fn(a, b) (bool array over [a, b)) is true; None if never."""
    a, step = i, 3000
    while a < N:
        b = min(N, a + step); m = fn(a, b)
        if m.any(): return a + int(np.argmax(m))
        a, step = b, step * 4
    return None

def walk(s, i, stop, target, trail=False):
    """(exit price buy form, exit minute, how). Stop wins a shared minute."""
    X = SIDE[s]; o, h, l = X["o"], X["h"], X["l"]
    level = {}
    def hit(a, b):
        st = stop
        if trail:
            st = np.maximum(stop, np.maximum.accumulate(X["upd"][i:b]))[a - i:]
        level["st"], level["a"] = st, a
        m = l[a:b] <= st + 1e-9
        return m if target is None else m | (h[a:b] >= target - 1e-9)
    k = first(i, hit)
    if k is None: return X["c"][N-1], N - 1, "end"
    st = level["st"][k - level["a"]] if trail else stop
    if l[k] <= st + 1e-9: return min(o[k], st), k, "stop"
    return (max(o[k], target) if k == i else target), k, "target"

def trade(s, i, T, sp, C, z):
    """sp = stop level. Returns (pips, R, exit minute, hours, how) or None if the stop is already gone."""
    X = SIDE[s]; px = X["fill"][i]
    if X["o"][i] <= sp: return None
    risk = px - sp
    if T in ("T1", "T2", "T3", "T5"):
        tg = {"T1": C + 0.2 * (z - C), "T2": z, "T3": px + 2 * risk, "T5": None}[T]
        ex, k, how = walk(s, i, sp, tg, trail=T == "T5")
        gain = ex - px
    else:
        one = px + risk
        ex, k, how = walk(s, i, sp, min(one, z))
        gain = ex - px
        if how == "target" and z > one:
            if k + 1 < N:
                ex2, k, how = walk(s, k + 1, px, z)
            else:
                ex2, how = X["c"][N-1], "end"
            gain = 0.5 * gain + 0.5 * (ex2 - px)
    pips = gain / PIP - EXTRA
    hours = (D.t[k] - D.t[i]) / np.timedelta64(1, "h")
    return pips, pips / (risk / PIP), k, hours, how, risk / PIP

def entry_minute(b):
    i = int(np.searchsorted(D.t, np.datetime64(pd.Timestamp(b["time"]) + pd.Timedelta(minutes=DELAY), "ns")))
    return i if i < N else None

KEYS = ("pips", "R", "k", "hours", "how", "risk")
def cells_at(v, b, fixed_risk=None):
    """All 20 cells for an entry at bar b. fixed_risk: {S: pips} replaces the stop by that distance."""
    q, st = stops(v, b); i = entry_minute(b); s = v["s"]
    if i is None: return {}
    C, z = s * q["close"], s * q["wtop"]
    out = {}
    for S, T in CELLS:
        sp = st[S] if fixed_risk is None else SIDE[s]["fill"][i] - fixed_risk[S] * PIP
        r = trade(s, i, T, sp, C, z)
        if r: out[S, T] = r
    return out

def mfe(v, b):
    q, st = stops(v, b); i = entry_minute(b); s = v["s"]; X = SIDE[s]; out = {}
    for S in STOPS:
        sp = st[S]
        if i is None or X["o"][i] <= sp: continue
        k = first(i, lambda a, c: X["l"][a:c] <= sp + 1e-9)
        end = N if k is None else k
        best = X["h"][i:end].max() if end > i else X["fill"][i]
        out[S] = (best - X["fill"][i]) / (X["fill"][i] - sp)
    return out

def bar_of(v, u):
    return next(b for b in v["bars"] if b["u"] == u)

def year_of(t):
    return 1 if t < own.YEARS[2][0] else 2

def metrics(d):
    """d: one cell, one year, sorted by entry."""
    R = d.R.values; e = d.sort_values("k", kind="stable").R.values
    c = np.r_[0, np.cumsum(e)]; run = best = 0
    for q in R > 0:
        run = 0 if q else run + 1; best = max(best, run)
    return dict(n=len(d), win=round(100 * (R > 0).mean(), 1), avgR=round(R.mean(), 3), totR=round(R.sum(), 2),
                pips=round(d.pips.sum()), maxddR=round(float((np.maximum.accumulate(c) - c).max()), 2), losing_run=best,
                totR_wo_best5=round(np.sort(R)[:-5].sum(), 2), med_hours=round(float(d.hours.median()), 1),
                med_stop_pips=round(float(d.risk.median()), 1), min_stop_pips=round(float(d.risk.min()), 1),
                open_at_end=int((d.how == "end").sum()))

def run_list(rows):
    out, fav = [], []
    for r in rows.itertuples():
        v = byid[r.visit]; b = bar_of(v, r.u); i = entry_minute(b)
        for (S, T), x in cells_at(v, b).items():
            out.append(dict(S=S, T=T, year=r.year, time=r.time, s=r.s, i=i, **dict(zip(KEYS, x))))
        for S, m in mfe(v, b).items():
            fav.append(dict(S=S, year=r.year, mfe=m))
    return pd.DataFrame(out).sort_values(["S", "T", "time"], kind="stable"), pd.DataFrame(fav)

real_rows = own.rows_for(vis, "E2")
real, real_mfe = run_list(real_rows)
touch, touch_mfe = run_list(own.rows_for(vis, "E1"))
print("entries", real_rows.groupby("year").size().to_dict(), flush=True)

# random baselines: common draw across cells
rng = np.random.default_rng(3)
tot = {m: {y: np.zeros((DRAWS, len(CELLS))) for y in (1, 2)} for m in ("rule", "dist")}
pool_mfe = []
cache = {}
for r in real_rows.itertuples():
    v = byid[r.visit]; y = r.year
    bars = [b for b in v["bars"][1:] if b["ok"] and b["time"] < np.datetime64(own.YEARS[y][1]) and own.entry_row(v, b)
            and entry_minute(b) is not None]
    _, st = stops(v, bar_of(v, r.u)); i0 = entry_minute(bar_of(v, r.u))
    dist = {S: (SIDE[r.s]["fill"][i0] - st[S]) / PIP for S in STOPS}
    pick = rng.integers(len(bars), size=DRAWS)
    for m in ("rule", "dist"):
        M = np.zeros((len(bars), len(CELLS)))
        for n, b in enumerate(bars):
            if m == "rule":
                if (id(v), b["u"]) not in cache: cache[id(v), b["u"]] = (cells_at(v, b), mfe(v, b))
                res = cache[id(v), b["u"]][0]
            else:
                res = cells_at(v, b, dist)
            M[n] = [res[c][1] if c in res else 0.0 for c in CELLS]
        tot[m][y] += M[pick]
    for b in bars:
        for S, x in cache[id(v), b["u"]][1].items():
            pool_mfe.append(dict(S=S, year=y, mfe=x, w=1 / len(bars)))
print("random done, pool bars", len(cache), flush=True)

table = []
for j, (S, T) in enumerate(CELLS):
    for y in (1, 2):
        d = real[(real.S == S) & (real["T"] == T) & (real.year == y)]
        e = touch[(touch.S == S) & (touch["T"] == T) & (touch.year == y)]
        row = dict(S=S, T=T, year=y, **metrics(d))
        tr, te = d.R.sum(), metrics(e)
        for m, p in (("rule", "rand"), ("dist", "randd")):
            a = tot[m][y][:, j]
            row.update({p + "_meanR": round(a.mean(), 2), p + "_p95R": round(np.quantile(a, .95), 2),
                        p + "_p": round(float((a >= tr - 1e-9).mean()), 3)})
        row.update({"touch_" + k: te[k] for k in ("n", "win", "avgR", "totR", "pips", "maxddR", "losing_run",
                                                  "totR_wo_best5", "med_hours")})
        table.append(row)
table = pd.DataFrame(table)
table.to_csv(HERE / "tables/cells.csv", index=False)
real.drop(columns=["i", "k"]).round(3).to_csv(HERE / "tables/trades.csv", index=False)

# favourable excursion
fav = []
for name, d in (("entry", real_mfe.assign(w=1.0)), ("random", pd.DataFrame(pool_mfe)), ("touch", touch_mfe.assign(w=1.0))):
    for (S, y), g in d.groupby(["S", "year"]):
        fav.append(dict(who=name, S=S, year=y, n=len(g) if name != "random" else round(g.w.sum()),
                        **{f"reach{k}R": round(100 * float(np.average(g.mfe >= k, weights=g.w)), 1) for k in (1, 2, 3, 5)}))
fav = pd.DataFrame(fav); fav.to_csv(HERE / "tables/mfe.csv", index=False)

# chance count
def counts(t1, t2, m1, m2, q1, q2):
    good = (t1 > 0) & (t2 > 0) & (t1 > m1) & (t2 > m2)
    return good.sum(-1), (good & (t1 >= q1) & (t2 >= q2)).sum(-1)
a1, a2 = tot["rule"][1], tot["rule"][2]
mean1, mean2 = a1.mean(0), a2.mean(0)
q1, q2 = np.quantile(a1, .95, axis=0), np.quantile(a2, .95, axis=0)
g, st_ = counts(a1, a2, mean1, mean2, q1, q2)
R1 = np.array([real[(real.S == S) & (real["T"] == T) & (real.year == 1)].R.sum() for S, T in CELLS])
R2 = np.array([real[(real.S == S) & (real["T"] == T) & (real.year == 2)].R.sum() for S, T in CELLS])
rg, rs = counts(R1, R2, mean1, mean2, q1, q2)
chance = pd.DataFrame([dict(kind=k, observed=int(o), chance_mean=round(float(x.mean()), 2), chance_p95=float(np.quantile(x, .95)),
                            p_at_least_observed=float((x >= o).mean())) for k, o, x in (("good", rg, g), ("strong", rs, st_))])
pos = ((a1 > 0) & (a2 > 0)).sum(1)
chance.loc[len(chance)] = ["positive_both_years", int(((R1 > 0) & (R2 > 0)).sum()), round(float(pos.mean()), 2),
                           float(np.quantile(pos, .95)), float((pos >= ((R1 > 0) & (R2 > 0)).sum()).mean())]
chance.to_csv(HERE / "tables/chance.csv", index=False)
pd.set_option("display.width", 250)
print(table[["S","T","year","n","win","avgR","totR","pips","maxddR","losing_run","totR_wo_best5","med_hours","med_stop_pips","min_stop_pips","open_at_end"]].to_string(index=False))
print(table[["S","T","year","totR","rand_meanR","rand_p95R","rand_p","randd_meanR","randd_p","touch_n","touch_totR","touch_avgR"]].to_string(index=False))
print(fav.to_string(index=False)); print(chance.to_string(index=False))
