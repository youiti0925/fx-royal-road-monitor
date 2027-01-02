"""python -B run.py  (rules: ../PLAN.md). Data < 2024-02-01."""
import time
from gen import *

T0 = time.time()
ROWS = {  # name: (direction frames, wave frames, entry frame)
    "B": (("D", "H4"), ("H4", "H1"), "M15"),
    "M": (("H4", "H1"), ("H1", "M15"), "M5"),
    "M-noH1": (("H4", "H1"), ("M15",), "M5"),
    "M'": (("D", "H4", "H1"), ("H1", "M15"), "M5"),
    "M'-noH1": (("D", "H4", "H1"), ("M15",), "M5"),
    "S": (("H1", "M15"), ("M15", "M5"), "M1"),
    "S'": (("D", "H4", "H1", "M15"), ("M15", "M5"), "M1"),
}
EXITS = ("E_frozen", "E_sym", "E_extreme")
EXTRA, DRAWS = 0.5, 1000
m = own.load()
assert m.t.max() < pd.Timestamp("2024-02-01")
D = Data(m); W = own.Walk(D); N = len(D.t)
TABLES = Path(__file__).resolve().parents[1] / "tables"
BID, ASK = W.bid, W.ask

def fill_index(when, delay):
    return int(np.searchsorted(D.t, np.datetime64(when, "ns") + np.timedelta64(delay, "m")))

def walk(s, i, stop, target):
    """own.Walk.one with chunked search. -> (gross pips, |fill-stop| pips, exit minute, how) or None if stop already gone."""
    inn, out = (ASK, BID) if s > 0 else (BID, ASK)
    px = inn[0][i]
    o, h, l = out[0], out[1], out[2]
    if (o[i] <= stop) if s > 0 else (o[i] >= stop): return None
    a, step = i, 200
    while a < N:
        b = min(N, a + step)
        if s > 0: hs, ht = l[a:b] <= stop + 1e-9, h[a:b] >= target - 1e-9
        else: hs, ht = h[a:b] >= stop - 1e-9, l[a:b] <= target + 1e-9
        any_ = hs | ht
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
        a, step = b, step * 6
    return s * (out[3][N-1] - px) / PIP, s * (px - stop) / PIP, N - 1, "end"

def levels(v, x):
    """(C, {exit: (stop, target)}) real prices, or None if entry_row rejects."""
    q = own.entry_row(v, x)
    if q is None: return None
    s, C, A = v["s"], q["close"], x["atrw"]
    return C, {"E_frozen": (q["stop"], q["target"]), "E_sym": (C - s * A, C + s * A), "E_extreme": (q["stop"], q["wtop"])}

def once(d):
    return own.once(d.to_dict("records")) if len(d) else d

def entries(vis):
    out = []
    for v in vis:
        x = own.pick(v, "E2")
        if x is None: continue
        r = own.entry_row(v, x)
        if r:
            r["x"] = x; r["v"] = v; out.append(r)
    d = pd.DataFrame(out)
    parts = []
    for y, (p, q) in own.YEARS.items():
        z = d[(d.time >= p) & (d.time < q)]
        keep = own.once(z.drop(columns=["x", "v"]).assign(i=z.index).to_dict("records"))
        parts.append(d.loc[keep.i].assign(year=y))
    return pd.concat(parts, ignore_index=True)

cache = {}
def visits(htf, s, dirs, etf):
    key = (htf, s, tuple(sorted({htf, *dirs})), etf)
    if key not in cache: cache[key] = detect(D, htf, s, dirs, etf)
    return cache[key]

def table(rows, ex, delay, extra):
    out = []
    for r in rows.itertuples():
        C, lv = levels(r.v, r.x); stop, tgt = lv[ex]; s = r.s
        i = fill_index(r.time, delay)
        base = dict(year=r.year, time=r.time, s=s, htf=r.htf, start=r.start, end=r.end, C=C, stop=stop, target=tgt,
                    stop_pips=s * (C - stop) / PIP, target_pips=s * (tgt - C) / PIP)
        res = walk(s, i, stop, tgt) if i < N else None
        if res is None:
            out.append(dict(base, pips=np.nan)); continue
        g, risk, k, how = res
        spread = (ASK[0][i] - BID[0][i]) / PIP
        out.append(dict(base, pips=g - extra, risk=risk, R=(g - extra) / risk, how=how, spread=spread,
                        entry_time=pd.Timestamp(D.t[i]), exit_time=pd.Timestamp(D.t[k]), k=k))
    return pd.DataFrame(out)

def dd(v):
    c = np.r_[0, np.cumsum(v)]
    return float((np.maximum.accumulate(c) - c).max())

def metrics(t, y):
    a, b = own.YEARS[y]; weeks = (b - a).days / 7
    skipped = int(t.pips.isna().sum()); x = t.dropna(subset=["pips"]).sort_values("time", kind="stable")
    e = x.sort_values("k", kind="stable"); p = x.pips.values
    run = best = 0
    for q in p > 0:
        run = 0 if q else run + 1; best = max(best, run)
    return dict(n=len(x), skipped=skipped, per_week=round(len(x) / weeks, 2), per_day=round(len(x) / weeks / 5, 2),
                win=round(100 * (p > 0).mean(), 1), geo_win=round(100 * (x.stop_pips / (x.stop_pips + x.target_pips)).mean(), 1),
                pips=round(p.sum(), 1), totR=round(x.R.sum(), 2), avgR=round(x.R.mean(), 3),
                maxddR=round(dd(e.R.values), 2), maxdd_pips=round(dd(e.pips.values), 1), worst_pips=round(p.min(), 1),
                worst_R=round(x.R.min(), 2), losing_run=best, med_target=round(x.target_pips.median(), 1),
                med_stop=round(x.stop_pips.median(), 1), tgt_under_3spread=round(100 * (x.target_pips < 3 * x.spread).mean(), 1),
                open_at_end=int((x.how == "end").sum()))

def null(rows, tabs, delay, seed):
    """Per exit and year: arrays (DRAWS,) of total pips and total R from random bars in the same visits."""
    rng = np.random.default_rng(seed)
    tot = {(e, y, k): np.zeros(DRAWS) for e in EXITS for y in (1, 2) for k in ("pips", "R")}
    for n, r in enumerate(rows.itertuples()):
        v, y, s = r.v, r.year, r.s
        end = np.datetime64(own.YEARS[y][1])
        el = [b for b in v["bars"][1:] if b["ok"] and b["time"] < end and b["c"] > b["stop"] and b["z"] > b["c"]]
        pick = rng.integers(len(el), size=DRAWS)
        uniq, inv = np.unique(pick, return_inverse=True)
        M = {e: np.zeros((len(uniq), 2)) for e in EXITS}
        dist = {e: (tabs[e].stop_pips.iat[n] * PIP, tabs[e].target_pips.iat[n] * PIP) for e in EXITS}
        for j, q in enumerate(uniq):
            b = el[q]; C = s * b["c"]; i = fill_index(b["time"], delay)
            if i >= N: continue
            for e in EXITS:
                sd, td = dist[e]
                res = walk(s, i, C - s * sd, C + s * td)
                if res: M[e][j] = res[0] - EXTRA, (res[0] - EXTRA) / res[1]
        for e in EXITS:
            tot[e, y, "pips"] += M[e][inv, 0]; tot[e, y, "R"] += M[e][inv, 1]
    return tot

# ---- reproduction of own.py with the big frames (next open, no extra) ----
od = own.Data(m); ovis = own.all_visits(od); ot = own.Walk(od).table(own.rows_for(ovis, "E2"))
bvis = [v for htf in ("H4", "H1") for s in (1, -1) for v in visits(htf, s, ("D", "H4"), "M15")]
key = lambda v: (v["htf"], v["s"], v["u"], str(v["end"]), tuple((b["u"], b["ok"], b["up"], b["stop"], b["z"]) for b in v["bars"]))
same_vis = [key(v) for v in ovis] == [key(v) for v in bvis]
brows = entries(bvis); gt = table(brows, "E_frozen", 0, 0.0)
rep = []
for y in (1, 2):
    a, b = ot[ot.year == y], gt[gt.year == y]
    rep.append(dict(year=y, own_n=len(a), gen_n=len(b), own_pips=round(a.pips.sum(), 1), gen_pips=round(b.pips.sum(), 1),
                    same_visits=same_vis, same_times=list(a.time) == list(b.time), max_abs_diff=float(np.abs(a.pips.values - b.pips.values).max())))
rep = pd.DataFrame(rep); rep.to_csv(TABLES / "reproduction.csv", index=False); print(rep.to_string(index=False), flush=True)
assert same_vis and list(rep.gen_n) == [56, 78] and list(rep.gen_pips.round()) == [815, 897] and rep.max_abs_diff.max() < 1e-6

res, keep_rows, draws = [], {}, {}
for ri, (name, (dirs, waves, etf)) in enumerate(ROWS.items()):
    vis = [v for htf in waves for s in (1, -1) for v in visits(htf, s, dirs, etf)]
    rows = entries(vis)
    main_delay = 0 if etf == "M1" else 1
    reads = [("main", main_delay, EXTRA), ("no_extra", main_delay, 0.0)]
    if etf == "M1": reads.append(("strict_ref", 1, EXTRA))
    tabs = {}
    for rd, dl, ex in reads:
        for e in EXITS:
            t = table(rows, e, dl, ex)
            if rd == "main": tabs[e] = t
            for y in (1, 2):
                res.append(dict(row=name, exit=e, reading=rd, year=y, **metrics(t[t.year == y], y)))
    tot = null(rows, tabs, main_delay, 100 + ri)
    draws[name] = tot
    for d in res:
        if d["row"] == name and d["reading"] == "main":
            for k, col in (("pips", "pips"), ("R", "totR")):
                a = tot[d["exit"], d["year"], k]
                d[f"rand_{k}_mean"] = round(float(a.mean()), 2); d[f"rand_{k}_p95"] = round(float(np.quantile(a, .95)), 2)
                d[f"p_{k}"] = float((a >= d[col] - 1e-9).mean())
    keep_rows[name] = (rows, tabs)
    pd.DataFrame(res).to_csv(TABLES / "results.csv", index=False)
    print(name, rows.groupby("year").size().to_dict(), f"{time.time()-T0:.0f}s", flush=True)

res = pd.DataFrame(res)
pd.concat([t.assign(row=n, exit=e).drop(columns=["k"]) for n, (_, tabs) in keep_rows.items() for e, t in tabs.items()]).round(3).to_csv(
    TABLES / "trades_main.csv.gz", index=False)

# flags and chance
def is_flag(p, r, mp, mr):
    return (p > 0) & (r > 0) & (p > mp) & (r > mr)
flags, chance = [], np.zeros(DRAWS)
for name in ROWS:
    if name == "B": continue
    for e in EXITS:
        ok, fake = True, np.ones(DRAWS, bool)
        for y in (1, 2):
            d = res[(res.row == name) & (res.exit == e) & (res.reading == "main") & (res.year == y)].iloc[0]
            P, R = draws[name][e, y, "pips"], draws[name][e, y, "R"]
            ok &= bool(is_flag(d.pips, d.totR, P.mean(), R.mean()))
            fake &= is_flag(P, R, P.mean(), R.mean())
        chance += fake
        if ok: flags.append((name, e))
pd.DataFrame([dict(cells=18, flagged=len(flags), chance_mean=round(float(chance.mean()), 3), chance_p95=float(np.quantile(chance, .95)),
                   p_at_least=float((chance >= len(flags)).mean()))]).to_csv(TABLES / "chance.csv", index=False)
print("FLAGS", flags, "chance mean", chance.mean(), "p95", np.quantile(chance, .95), flush=True)

# union with B (E_frozen), one position per wave
def union(a, b):
    d = pd.concat([a.assign(src="B"), b.assign(src="row")]).dropna(subset=["pips"]).sort_values(["time", "htf"], kind="stable")
    kept, open_ = [], {1: [], -1: []}
    for r in d.to_dict("records"):
        if any(r["start"] <= e and st <= r["end"] for st, e in open_[r["s"]]): continue
        open_[r["s"]].append((r["start"], r["end"])); kept.append(r)
    return pd.DataFrame(kept)

comb = []
bt = keep_rows["B"][1]["E_frozen"]
for label, t in [("B alone", bt.dropna(subset=["pips"]))] + [(f"B + {n} {e}", union(bt, keep_rows[n][1][e])) for n, e in flags]:
    for y in (1, 2):
        g = t[t.year == y].sort_values("k", kind="stable")
        a, b = own.YEARS[y]
        d = dict(set=label, year=y, n=len(g), from_B=int((g.src == "B").sum()) if "src" in g else len(g),
                 per_week=round(len(g) / ((b - a).days / 7), 2), pips=round(g.pips.sum(), 1), totR=round(g.R.sum(), 2),
                 max_open=max(int(((g.entry_time <= x) & (g.exit_time > x)).sum()) for x in g.entry_time))
        for f in (.01, .02):
            c = np.r_[1.0, np.cumprod(1 + f * g.R.values)]
            d[f"growth{int(f*100)}_pct"] = round(100 * (c[-1] - 1), 1)
            d[f"dd{int(f*100)}_pct"] = round(float(100 * (1 - c / np.maximum.accumulate(c)).max()), 1)
        comb.append(d)
pd.DataFrame(comb).to_csv(TABLES / "combined.csv", index=False)
pd.set_option("display.width", 250)
print(pd.DataFrame(comb).to_string(index=False))
print(f"data max {m.t.max()}  {time.time()-T0:.0f}s")
