"""python -B run.py  (rules: ../PLAN.md). Experiment. Prices < 2024-02-01 (loader of ../yucheru_claims)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "yucheru_claims/code"))
import numpy as np, pandas as pd
import claims as C
T, t, N, PIP, MIN = C.T, C.t, C.N, C.PIP, C.MIN
BO, BL, BC, AO, AH = C.BO, C.BL, C.BC, C.AO, C.AH
YR, COST, DRAWS = C.YR, C.COST, C.DRAWS
assert t.max() < np.datetime64("2024-02-01")
rng = np.random.default_rng(1)
ROWS, TRADES = [], []
MAJOR = ("CPI", "jobs", "FOMC")

e = pd.read_csv(HERE / "data/events.csv")
USE = ["cpi_mm", "core_mm", "cpi_yy", "nfp", "unemp", "retail_mm", "retail_core_mm", "ism_m", "ism_s", "rate"]
e = e[e.series.isin(USE)].copy()
e["s"] = np.sign((e.actual - e.forecast).round(6)) * np.where(e.series == "unemp", -1, 1)
EV = []
for (d, hm, kind), g in e.groupby(["date", "ny_time", "kind"], sort=True):
    by = dict(zip(g.series, g.s.astype(int)))
    EV.append(dict(date=d, hm=hm, kind=kind, s=int(np.sign(g.s.sum())), core=by.get("core_mm"), nfp=by.get("nfp")))
pd.DataFrame(EV).to_csv(HERE / "tables/signs.csv", index=False)
RDAYS = {v["date"] for v in EV}
HS = ["30m", "rest", "1d", "3d", "5d"]


def rel(date, hm):
    """release minute index and p0, or None if there are no prices there."""
    r = C.utc(date, hm); i = C.idx(r)
    if i == 0 or C.idx(r + 31 * MIN) >= N or t[i] - r > 5 * MIN: return None
    return r, float(BC[i-1])


def moves(date, hm):
    """raw bid moves in pips per horizon (nan if past the data end), and the 30-minute sign."""
    v = rel(date, hm)
    if v is None: return None
    r, p0 = v; k = C.idx(r + 31 * MIN)
    out = {"30m": (BC[C.idx(r + 30 * MIN) - 1] - p0) / PIP}
    for h in HS[1:]:
        x = C.idx(C.utc(date, "16:55")) if h == "rest" else C.later(k, int(h[0]))
        out[h] = (BO[x] - BO[k]) / PIP if x < N else np.nan
    out["price"] = int(np.sign(round(out["30m"], 4)))
    return out


_pool = {}


def pool_days(y, weekday, hm):
    key = (y, weekday, hm)
    if key not in _pool:
        a, b = YR[y]
        _pool[key] = [str(d.date()) for d in pd.bdate_range(a, b - pd.Timedelta("1D"))
                      if d.weekday() == weekday and str(d.date()) not in RDAYS and rel(str(d.date()), hm) is not None]
    return _pool[key]


_pm = {}


def pool_moves(y, date, hm, h):
    key = (y, pd.Timestamp(date).weekday(), hm)
    if key not in _pm: _pm[key] = [moves(d, hm) for d in pool_days(*key)]
    v = np.array([m[h] for m in _pm[key]], float)
    return v[~np.isnan(v)]


for v in EV:
    v["m"] = moves(v["date"], v["hm"]); v["y"] = None
    if v["m"] is not None:
        v["y"] = C.year_of(C.idx(C.utc(v["date"], v["hm"])))
skipped = [(v["date"], v["kind"]) for v in EV if v["m"] is None]
print("releases", len(EV), "no prices:", skipped)


def row(item, cell, y, n, real, draws, pips=None, flagged=True, **kw):
    r = dict(item=item, cell=cell, year=y, n=n, real=round(float(real), 1) if n else np.nan, pips=None if pips is None else round(float(pips)),
             rand_mean=np.nan, p=np.nan, flaggable=flagged, **kw)
    if n and len(draws):
        r.update(rand_mean=round(float(np.mean(draws)), 1), p=round(float((np.asarray(draws) >= real - 1e-9).mean()), 3))
    ROWS.append(r)


def direction(item, cell, events, sign, h, flagged):
    for y in ("y1", "y2", "both"):
        g = [v for v in events if v["y"] in (YR if y == "both" else [y]) and sign(v) and not np.isnan(v["m"][h])]
        if not g: continue
        s = np.array([sign(v) for v in g]); mv = np.array([v["m"][h] for v in g])
        pools = [pool_moves(v["y"], v["date"], v["hm"], h) for v in g]
        draws = np.sum([si * rng.choice(p, DRAWS) for si, p in zip(s, pools)], axis=0)
        unc_hit = 100 * np.mean([(si * p > 0).mean() for si, p in zip(s, pools)])
        row(item, cell, y, len(g), (s * mv).sum(), draws, pips=(s * mv).sum(), flagged=flagged and y != "both",
            hit=round(100 * np.mean(s * mv > 0)), uncond_hit=round(float(unc_hit)), per_event=round(float(np.mean(s * mv)), 1))


POOLS = {"ALL": [v for v in EV if v["m"]], "MAJOR": [v for v in EV if v["m"] and v["kind"] in MAJOR]}
sur = lambda v: v["s"]
for pool, evs in POOLS.items():
    for h in HS:
        direction("S1", f"{pool} {h}", evs, sur, h, True)
        if h != "30m":
            direction("S1-proxy", f"{pool} {h} (events with a surprise)", evs, lambda v: v["m"]["price"] if v["s"] else 0, h, False)
for h in HS:
    for k in ("CPI", "jobs", "ISMm", "ISMs", "retail", "FOMC"):
        direction("S1-type", f"{k} {h}", [v for v in POOLS["ALL"] if v["kind"] == k], sur, h, False)
    direction("S1-type", f"core m/m only {h}", [v for v in POOLS["ALL"] if v["kind"] == "CPI"], lambda v: v["core"], h, False)
    direction("S1-type", f"payrolls only {h}", [v for v in POOLS["ALL"] if v["kind"] == "jobs"], lambda v: v["nfp"], h, False)


# ---------------- S2
def fill(i, x, s, stop):
    """(pips, exit minute); same as claims.trade but with the exit minute."""
    p = C.trade(i, x, s, stop); z = min(x, N); k = None
    if stop is not None:
        k = C.first((lambda sl: BL[sl] <= stop) if s > 0 else (lambda sl: AH[sl] >= stop), i, z)
    return p, (k if k is not None else min(x, N - 1))


def entry(date, hm, s, delay, stopped):
    """(entry minute, distance to p0 or None) or None if no trade."""
    r, p0 = rel(date, hm); i = C.idx(r + delay * MIN)
    if not stopped: return i, None
    px, out = (AO[i], BO[i]) if s > 0 else (BO[i], AO[i])
    if not (s * (px - p0) > 0 and s * (out - p0) > 0): return None
    return i, s * (px - p0)


def trades_stats(item, cell, events, sign, delay, stopped, H, flagged):
    res = []
    for v in events:
        s = sign(v)
        if not s or v["y"] is None: continue
        en = entry(v["date"], v["hm"], s, delay, stopped)
        if en is None: continue
        i, dist = en
        p, x = fill(i, C.later(i, H), s, None if dist is None else (AO[i] if s > 0 else BO[i]) - s * dist)
        pool = []
        ny = pd.Timestamp(t[i]).tz_localize("UTC").tz_convert("America/New_York")
        for d in pool_days(v["y"], ny.weekday(), v["hm"]):
            j = C.idx(C.utc(d, ny.strftime("%H:%M")))
            if j >= N or C.year_of(j) is None: continue
            q = AO[j] if s > 0 else BO[j]
            pool.append(C.trade(j, C.later(j, H), s, None if dist is None else q - s * dist))
        res.append(dict(y=v["y"], p=p, x=x, pool=np.array(pool)))
        TRADES.append(dict(item=item, cell=cell, date=v["date"], kind=v["kind"], side=s, entry=str(t[i])[:16], exit=str(t[x])[:16], pips=round(p, 1)))
    for y in ("y1", "y2", "both"):
        g = sorted([r for r in res if y == "both" or r["y"] == y], key=lambda r: r["x"])
        if not g: continue
        p = np.array([r["p"] for r in g]); eq = np.r_[0, np.cumsum(p)]
        a, b = (YR["y1"][0], YR["y2"][1]) if y == "both" else YR[y]
        draws = np.sum([rng.choice(r["pool"], DRAWS) for r in g], axis=0)
        row(item, cell, y, len(g), p.sum(), draws, pips=p.sum(), flagged=flagged and y != "both", per_event=round(float(p.mean()), 1),
            hit=round(100 * np.mean(p > 0)), maxdd=round(float((np.maximum.accumulate(eq) - eq).max())),
            per_month=round(p.sum() / ((b - a).days / T.MONTH)), wo_best=round(p.sum() - p.max()))


for pool, evs in POOLS.items():
    for H in (1, 3, 5):
        for ver, stopped in (("stop p0", True), ("time only", False)):
            trades_stats("S2", f"{pool} {H}d {ver}", evs, sur, 5, stopped, H, True)
        trades_stats("S2-proxy", f"{pool} {H}d events with surprise", evs, lambda v: v["m"]["price"] if v["s"] else 0, 31, True, H, False)
        trades_stats("S2-proxy", f"{pool} {H}d all releases", evs, lambda v: v["m"]["price"], 31, True, H, False)

# ---------------- S3
for pool, evs in POOLS.items():
    dis = [v for v in evs if v["s"] and v["m"]["price"] and v["s"] != v["m"]["price"]]
    agr = [v for v in evs if v["s"] and v["m"]["price"] == v["s"]]
    print("S3", pool, "disagree", len([v for v in dis if v["y"]]), "agree", len([v for v in agr if v["y"]]))
    for h in ("1d", "3d"):
        direction("S3", f"{pool} disagree {h} surprise side", dis, sur, h, pool == "ALL")
        direction("S3-ref", f"{pool} agree {h}", agr, sur, h, False)


# ---------------- S4
def positions(evs, delay=5):
    """evs: [(date, hm, s)] sorted; position per minute."""
    pos = np.zeros(N, np.int8)
    at = [C.idx(C.utc(d, h) + delay * MIN) for d, h, _ in evs]
    for k, (_, _, s) in enumerate(evs):
        pos[at[k]:(at[k+1] if k + 1 < len(at) else N)] = s
    return pos


def changes(pos):
    i0 = T.i0
    j = np.flatnonzero(np.diff(pos[i0:])) + 1 + i0
    return [(i0, int(pos[i0]))] + [(int(i), int(pos[i])) for i in j]


end, st = T.states()["R6"]
j = np.searchsorted(end, t - MIN, side="right") - 1
R6 = np.where(j >= 0, st[np.clip(j, 0, None)], 0)
both = lambda pos: np.where(pos == R6, pos, 0).astype(np.int8)
major = [(v["date"], v["hm"], v["s"]) for v in EV if v["kind"] in MAJOR]
P = positions(major)

draws = {(c, y): [] for c in ("surprise alone", "surprise + price rule") for y in YR}
spec = [("y1" if pd.Timestamp(d) < YR["y2"][0] else "y2", pd.Timestamp(d).weekday(), h, s) for d, h, s in major]
for _ in range(DRAWS):
    used, fake = set(), []
    for y, wd, h, s in spec:
        pool = pool_days(y, wd, h)
        while True:
            d = pool[rng.integers(len(pool))]
            if (d, h) not in used: break
        used.add((d, h)); fake.append((d, h, s))
    fp = positions(sorted(fake))
    for c, q in (("surprise alone", fp), ("surprise + price rule", both(fp))):
        ch = changes(q)
        for y, (a, b) in YR.items(): draws[c, y].append(C.period_total(ch, a, b))


def state_rows(cell, pos, flagged):
    segs = T.segments(changes(pos)); V = np.array([T.seg_value(s) for s in segs])
    for y, (a, b) in {**YR, "both": (C.START, C.CUT)}.items():
        m = T.measure(segs, V, a, b)
        row("S4" if flagged else "S4-ref", cell, y, m["trades"], m["pips"], draws.get((cell, y), []), pips=m["pips"],
            flagged=flagged and y != "both", per_month=m["per_month"], maxdd=m["maxdd"], wo_best=m["wo_best"], flat_pct=m["flat_pct"])


state_rows("surprise + price rule", both(P), True)
state_rows("surprise alone", P, True)
state_rows("price rule alone", R6.astype(np.int8), False)
proxy_ch, proxy_pos = C.bias_changes([(d, h) for _, d, h in C.EVENTS])
state_rows("proxy news bias (C2) alone", proxy_pos, False)
state_rows("proxy + price rule", both(proxy_pos), False)

R = pd.DataFrame(ROWS); R.to_csv(HERE / "tables/results.csv", index=False)
pd.DataFrame(TRADES).to_csv(HERE / "tables/trades.csv", index=False)
F = []
for (item, cell), g in R[R.flaggable].groupby(["item", "cell"], sort=False):
    ok = len(g) == 2 and bool((g.real > g.rand_mean).all()) and bool((g.pips > 0).all())
    F.append(dict(item=item, cell=cell, flag=ok, strict=ok and bool((g.p <= .05).all())))
F = pd.DataFrame(F); F.to_csv(HERE / "tables/flags.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 1000)
for item, g in R[R["item"] != "S1-type"].groupby("item", sort=False):
    print("==", item); print(g.drop(columns=["item", "flaggable"]).dropna(axis=1, how="all").to_string(index=False))
print("cells", len(F), "flagged", int(F.flag.sum()), "strict", int(F.strict.sum()))
print(F[F.flag].to_string(index=False))
