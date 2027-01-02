"""python -B run_up.py  (rules: ../PLAN.md, addendum). Data < 2024-02-01."""
import time
from gen import *

T0 = time.time()
ROWS = {"L": (("W", "D"), ("D", "H4"), "H1"), "L2": (("D", "H4"), ("D", "H4"), "H1"), "B": (("D", "H4"), ("H4", "H1"), "M15")}
EXITS = {"E_frozen": 0, "E_sym": 0, "E_extreme": 0, "E_hold5": 5, "E_hold10": 10}
EXTRA, DRAWS, DELAY = 0.5, 1000, 1
m = own.load()
assert m.t.max() < pd.Timestamp("2024-02-01")
D = Data(m); W = own.Walk(D); N = len(D.t); BID, ASK = W.bid, W.ask
D.B["W"] = weekly(m)
TABLES = Path(__file__).resolve().parents[1] / "tables"
WSTART = pd.Timestamp("2022-09-05")
day = pd.factorize((m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")).dt.normalize(), sort=True)[0]
day_last = np.r_[np.flatnonzero(np.diff(day)), N - 1]

def window(row, y):
    a, b = own.YEARS[y]
    return (max(a, WSTART) if row == "L" else a), b

def fill_index(when):
    return int(np.searchsorted(D.t, np.datetime64(when, "ns") + np.timedelta64(DELAY, "m")))

def walk(s, i, stop, target=None, days=0):
    """-> (gross pips, |fill-stop| pips, exit minute, how) or None if the stop is already gone."""
    inn, out = (ASK, BID) if s > 0 else (BID, ASK)
    px = inn[0][i]; o, h, l = out[0], out[1], out[2]
    if (o[i] <= stop) if s > 0 else (o[i] >= stop): return None
    last, how_end = N, "end"
    if days:
        d = day[i] + days
        if d < day[-1]: last, how_end = day_last[d] + 1, "time"
    a, step = i, 2000
    while a < last:
        b = min(last, a + step)
        hs = (l[a:b] <= stop + 1e-9) if s > 0 else (h[a:b] >= stop - 1e-9)
        any_ = hs if target is None else hs | ((h[a:b] >= target - 1e-9) if s > 0 else (l[a:b] <= target + 1e-9))
        k = int(any_.argmax())
        if any_[k]:
            q = a + k
            if hs[k]:
                gap = (o[q] <= stop) if s > 0 else (o[q] >= stop)
                ex, how = (o[q] if gap else stop), "stop"
            else:
                ex, how = target, "target"
                if q == i and ((o[q] >= target) if s > 0 else (o[q] <= target)): ex = o[q]
            return s * (ex - px) / PIP, s * (px - stop) / PIP, q, how
        a, step = b, step * 4
    return s * (out[3][last-1] - px) / PIP, s * (px - stop) / PIP, last - 1, how_end

def levels(v, x):
    q = own.entry_row(v, x); s, C, A = v["s"], q["close"], x["atrw"]
    return C, {"E_frozen": (q["stop"], q["target"]), "E_sym": (C - s * A, C + s * A), "E_extreme": (q["stop"], q["wtop"]),
               "E_hold5": (q["stop"], None), "E_hold10": (q["stop"], None)}

def entries(vis, row):
    out = []
    for v in vis:
        x = own.pick(v, "E2")
        if x is None: continue
        r = own.entry_row(v, x)
        if r:
            r["x"] = x; r["v"] = v; out.append(r)
    d = pd.DataFrame(out); parts = []
    for y in (1, 2):
        p, q = window(row, y)
        z = d[(d.time >= p) & (d.time < q)]
        if not len(z): continue
        keep = own.once(z.drop(columns=["x", "v"]).assign(i=z.index).to_dict("records"))
        parts.append(d.loc[keep.i].assign(year=y))
    return pd.concat(parts, ignore_index=True)

def table(rows, ex):
    out = []
    for r in rows.itertuples():
        C, lv = levels(r.v, r.x); stop, tgt = lv[ex]; s = r.s; i = fill_index(r.time)
        base = dict(year=r.year, time=r.time, s=s, htf=r.htf, C=C, stop=stop, target=tgt, stop_pips=s * (C - stop) / PIP,
                    target_pips=np.nan if tgt is None else s * (tgt - C) / PIP)
        res = walk(s, i, stop, tgt, EXITS[ex]) if i < N else None
        if res is None:
            out.append(dict(base, pips=np.nan)); continue
        g, risk, k, how = res
        out.append(dict(base, pips=g - EXTRA, risk=risk, R=(g - EXTRA) / risk, how=how, spread=(ASK[0][i] - BID[0][i]) / PIP,
                        entry_time=pd.Timestamp(D.t[i]), exit_time=pd.Timestamp(D.t[k]), k=k,
                        hold_days=int(day[k] - day[i])))
    return pd.DataFrame(out)

def dd(v):
    c = np.r_[0, np.cumsum(v)]
    return float((np.maximum.accumulate(c) - c).max())

def metrics(t, row, y):
    a, b = window(row, y); weeks = (b - a).days / 7
    x = t.dropna(subset=["pips"]).sort_values("time", kind="stable")
    out = dict(n=len(x), skipped=int(t.pips.isna().sum()), weeks=round(weeks, 1), per_week=round(len(x) / weeks, 2))
    if not len(x): return out
    e = x.sort_values("k", kind="stable"); p = x.pips.values
    out.update(win=round(100 * (p > 0).mean(), 1),
               geo_win=round(100 * (x.stop_pips / (x.stop_pips + x.target_pips)).mean(), 1) if x.target_pips.notna().all() else np.nan,
               pips=round(p.sum()), totR=round(x.R.sum(), 2), avgR=round(x.R.mean(), 3), maxddR=round(dd(e.R.values), 2),
               maxdd_pips=round(dd(e.pips.values)), worst_pips=round(p.min()), med_target=np.nan if x.target_pips.isna().all() else round(x.target_pips.median()),
               med_stop=round(x.stop_pips.median()), med_hold_days=float(x.hold_days.median()), open_at_end=int((x.how == "end").sum()),
               max_open=max(int(((x.entry_time <= q) & (x.exit_time > q)).sum()) for q in x.entry_time))
    for nm, g in (("long", x[x.s > 0]), ("short", x[x.s < 0])):
        out.update({nm + "_n": len(g), nm + "_pips": round(g.pips.sum()), nm + "_R": round(g.R.sum(), 2)})
    return out

cache = {}
def visits(htf, s, dirs, etf):
    key = (htf, s, tuple(sorted({htf, *dirs})), etf)
    if key not in cache: cache[key] = detect(D, htf, s, dirs, etf)
    return cache[key]

def pools(row, dirs, etf):
    """(b) direction-day and (c) any bar: entry-bar close times per (year, side)."""
    L = D.bars(etf)["end"]; ok = {}
    for s in (1, -1):
        o = np.ones(len(L), bool)
        for tf in dirs:
            j = np.searchsorted(D.bars(tf)["end"], L, side="right") - 1
            o &= (j >= 0) & (D.state(tf, s)[0][np.clip(j, 0, None)] == 1)
        ok[s] = o
    b, c = {}, {}
    for y in (1, 2):
        p, q = window(row, y)
        inw = (L >= np.datetime64(p)) & (L < np.datetime64(q)) & (np.searchsorted(D.t, L + np.timedelta64(DELAY, "m")) < N)
        for s in (1, -1):
            b[y, s] = L[inw & ok[s]]; c[y, s] = L[inw]
    return b, c

def null(rows, tabs, row, dirs, etf, seed):
    rng = np.random.default_rng(seed); pb, pc = pools(row, dirs, etf)
    tot = {(k, e, y, u): np.zeros(DRAWS) for k in "abc" for e in EXITS for y in (1, 2) for u in ("pips", "R")}
    for n, r in enumerate(rows.itertuples()):
        v, y, s = r.v, r.year, r.s; end = np.datetime64(window(row, y)[1])
        el = [b for b in v["bars"][1:] if b["ok"] and b["time"] < end and b["c"] > b["stop"] and b["z"] > b["c"]]
        dist = {e: (tabs[e].stop_pips.iat[n] * PIP, tabs[e].target_pips.iat[n] * PIP) for e in EXITS}
        Lc = D.bars(etf)
        for kind in "abc":
            if kind == "a":
                times = np.array([b["time"] for b in el]); closes = np.array([s * b["c"] for b in el])
            else:
                times = (pb if kind == "b" else pc)[y, s]
                closes = Lc["c"][np.searchsorted(Lc["end"], times)]
            pick = rng.integers(len(times), size=DRAWS)
            uniq, inv = np.unique(pick, return_inverse=True)
            M = {e: np.zeros((len(uniq), 2)) for e in EXITS}
            for j, q in enumerate(uniq):
                i = fill_index(times[q]); C = closes[q]
                if i >= N: continue
                for e, days in EXITS.items():
                    sd, td = dist[e]
                    res = walk(s, i, C - s * sd, None if days else C + s * td, days)
                    if res: M[e][j] = res[0] - EXTRA, (res[0] - EXTRA) / res[1]
            for e in EXITS:
                tot[kind, e, y, "pips"] += M[e][inv, 0]; tot[kind, e, y, "R"] += M[e][inv, 1]
    return tot

res, trades, chance = [], [], np.zeros(DRAWS)
for ri, (name, (dirs, waves, etf)) in enumerate(ROWS.items()):
    vis = [v for htf in waves for s in (1, -1) for v in visits(htf, s, dirs, etf)]
    rows = entries(vis, name)
    tabs = {e: table(rows, e) for e in EXITS}
    tot = null(rows, tabs, name, dirs, etf, 200 + ri)
    if name != "B":
        for e in EXITS:
            fake = np.ones(DRAWS, bool)
            for y in (1, 2):
                P, R = tot["a", e, y, "pips"], tot["a", e, y, "R"]
                fake &= (P > 0) & (R > 0) & (P > P.mean()) & (R > R.mean())
            chance += fake
    for e, t in tabs.items():
        trades.append(t.assign(row=name, exit=e).drop(columns="k"))
        for y in (1, 2):
            d = dict(row=name, exit=e, year=y, **metrics(t[t.year == y], name, y))
            for kind in "abc":
                for u, col in (("pips", "pips"), ("R", "totR")):
                    a = tot[kind, e, y, u]
                    d[f"{kind}_{u}_mean"] = round(float(a.mean()), 2); d[f"{kind}_{u}_p95"] = round(float(np.quantile(a, .95)), 2)
                    d[f"{kind}_{u}_p"] = float((a >= d[col] - 1e-9).mean())
            res.append(d)
    print(name, rows.groupby("year").size().to_dict(), rows.htf.value_counts().to_dict(), f"{time.time()-T0:.0f}s", flush=True)

res = pd.DataFrame(res); res.to_csv(TABLES / "results_up.csv", index=False)
pd.concat(trades).to_csv(TABLES / "trades_up.csv", index=False, float_format="%.3f")
ok = res.assign(f=(res.pips > 0) & (res.totR > 0) & (res.pips > res.a_pips_mean) & (res.totR > res.a_R_mean))
ok = ok[ok.row != "B"].groupby(["row", "exit"]).f.all()
flags = list(ok[ok].index)
pd.DataFrame([dict(cells=10, flagged=len(flags), chance_mean=round(float(chance.mean()), 2), chance_p95=float(np.quantile(chance, .95)),
                   p_at_least=float((chance >= len(flags)).mean()))]).to_csv(TABLES / "chance_up.csv", index=False)
print("FLAGS", flags, "chance", chance.mean(), np.quantile(chance, .95), (chance >= len(flags)).mean())
b = res[(res.row == "B") & (res.exit == "E_frozen")]
assert list(b.n) == [56, 78]
pd.set_option("display.width", 300)
print(res[["row","exit","year","n","per_week","win","geo_win","pips","totR","avgR","maxddR","maxdd_pips","worst_pips","med_target","med_stop","med_hold_days","open_at_end","max_open"]].to_string(index=False))
print(res[["row","exit","year","long_n","long_pips","long_R","short_n","short_pips","short_R"]].to_string(index=False))
print(res[["row","exit","year","totR","a_R_mean","a_R_p95","a_R_p","b_R_mean","b_R_p","c_R_mean","c_R_p"]].to_string(index=False))
print(res[["row","exit","year","pips","a_pips_mean","a_pips_p","b_pips_mean","b_pips_p","c_pips_mean","c_pips_p"]].to_string(index=False))
print(f"data max {m.t.max()} {time.time()-T0:.0f}s")
