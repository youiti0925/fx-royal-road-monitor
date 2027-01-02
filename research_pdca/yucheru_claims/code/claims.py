"""python -B claims.py  (rules: ../PLAN.md). Experiment. Prices and series < 2024-02-01."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "big_trend/code"))
import numpy as np, pandas as pd
import trend as T
from own import PIP

t, N, DB, START, CUT, COST, DRAWS = T.t, len(T.t), T.DB, T.START, T.CUT, T.COST, T.DRAWS
BO, BH, BL, BC, AO, AH, AL, AC = T.BO, T.BH, T.BL, T.BC, T.AO, T.AH, T.AL, T.AC
YR = {"y1": T.PERIODS["y1"], "y2": T.PERIODS["y2"]}
MIN = np.timedelta64(1, "m")
assert t.max() < np.datetime64("2024-02-01")
rng = np.random.default_rng(1)
ROWS, EXTRA = [], []


def year_of(i):
    x = t[i]
    for y, (a, b) in YR.items():
        if np.datetime64(a) <= x < np.datetime64(b): return y
    return None


def utc(date, hm, tz="America/New_York"):
    x = pd.Timestamp(f"{pd.Timestamp(date).date()} {hm}").tz_localize(tz).tz_convert("UTC").tz_localize(None)
    return np.datetime64(x, "ns")


def idx(x):
    return int(np.searchsorted(t, x))


def first(mask_fn, a, b, chunk=4000):
    """first minute in [a,b) where mask_fn(slice) is true, else None."""
    while a < b:
        z = min(a + chunk, b)
        m = mask_fn(slice(a, z))
        k = int(np.argmax(m))
        if m[k]: return a + k
        a, chunk = z, chunk * 2
    return None


def add(item, cell, y, n, real, draws, lower=False, pips=None, unit="pips", flagged=True, **kw):
    draws = np.asarray(draws, float); draws = draws[~np.isnan(draws)]
    row = dict(item=item, cell=cell, year=y, n=n, real=round(float(real), 3), unit=unit,
               rand_mean=np.nan, rand_p95=np.nan, p=np.nan, pips=None if pips is None else round(float(pips), 1),
               lower=lower, flaggable=flagged, **kw)
    if len(draws) and n:
        row.update(rand_mean=round(float(draws.mean()), 3),
                   rand_p95=round(float(np.quantile(draws, .05 if lower else .95)), 3),
                   p=round(float(((draws <= real + 1e-9) if lower else (draws >= real - 1e-9)).mean()), 3))
    ROWS.append(row)


# ---------------- days
day_end = pd.DatetimeIndex(DB["end"])
NYD = day_end.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None).normalize()
DLO = np.searchsorted(t, DB["start"]); DHI = np.searchsorted(t, DB["end"])
keep = (NYD.weekday < 5) & (DB["end"] <= np.datetime64(CUT)) & (DHI > DLO)
DAYS = pd.DataFrame(dict(date=NYD, lo=DLO, hi=DHI, o=DB["o"], h=DB["h"], l=DB["l"], c=DB["c"]))[keep].reset_index(drop=True)


# ---------------- releases
def releases():
    drop = {"2022-02-08", "2023-02-10", "2024-01-10"}
    ev = []
    for kind, rid in (("CPI", 10), ("jobs", 50)):
        for d in (HERE / f"data/release_{rid}.txt").read_text().split():
            if d not in drop and d < "2024-02-01": ev.append((kind, d, "08:30"))
    fomc = ("2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 "
            "2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31").split()
    ev += [("FOMC", d, "14:00") for d in fomc]
    return sorted(ev, key=lambda e: e[1] + e[2])


EVENTS = releases()
RDAYS = {e[1] for e in EVENTS}
_cache = {}


def news(date, hm):
    """(release minute, p0, direction, entry minute) or None."""
    key = (date, hm)
    if key not in _cache:
        r = utc(date, hm)
        i, j, e = idx(r), idx(r + 30 * MIN), idx(r + 31 * MIN)
        if i == 0 or e >= N or t[i] - r > 5 * MIN: _cache[key] = None
        else: _cache[key] = (r, float(BC[i-1]), int(np.sign(round(BC[j-1] - BC[i-1], 6))), e)
    return _cache[key]


def later(i, n):
    """minute index at the same NY clock time n weekdays later."""
    x = pd.Timestamp(t[i]).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    d = np.busday_offset(x.date(), n, roll="forward")
    return idx(utc(str(d), x.strftime("%H:%M")))


def trade(i, x, s, stop=None):
    """market in at minute i, out at open of minute x (or data end); optional stop."""
    px = AO[i] if s > 0 else BO[i]
    z = min(x, N)
    if stop is not None:
        k = first((lambda sl: BL[sl] <= stop) if s > 0 else (lambda sl: AH[sl] >= stop), i, z)
        if k is not None:
            ex = min(BO[k], stop) if s > 0 else max(AO[k], stop)
            return s * (ex - px) / PIP - COST
    ex = (BO[x] if s > 0 else AO[x]) if x < N else (BC[-1] if s > 0 else AC[-1])
    return s * (ex - px) / PIP - COST


def pool_dates(y, weekday):
    a, b = YR[y]
    return [d for d in pd.bdate_range(a, b - pd.Timedelta("1D")) if d.weekday() == weekday and str(d.date()) not in RDAYS]


def c1():
    trades = []
    for kind, date, hm in EVENTS:
        nw = news(date, hm)
        if nw is None or nw[2] == 0: continue
        r, p0, d, e = nw
        if year_of(e) is None: continue
        # follow
        px = AO[e] if d > 0 else BO[e]
        if d * (px - p0) > 0 and d * ((BO[e] if d > 0 else AO[e]) - p0) > 0:
            trades.append(("follow", kind, e, d, d * (px - p0), p0))
        k = first((lambda sl: BL[sl] <= p0) if d > 0 else (lambda sl: BH[sl] >= p0), e, min(later(e, 5), N))
        if k is not None and k + 1 < N and year_of(k + 1):
            trades.append(("fade", kind, k + 1, -d, None, p0))
    for mode in ("follow", "fade"):
        for H in (1, 3, 5):
            res = []
            for m, kind, i, s, dist, p0 in trades:
                if m != mode: continue
                real = trade(i, later(i, H), s, p0 if m == "follow" else None)
                x = pd.Timestamp(t[i]).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
                y = year_of(i); pool = []
                for dd in pool_dates(y, x.weekday()):
                    j = idx(utc(dd, x.strftime("%H:%M")))
                    if j >= N or year_of(j) is None: continue
                    q = AO[j] if s > 0 else BO[j]
                    pool.append(trade(j, later(j, H), s, None if dist is None else q - s * dist))
                res.append((y, kind, i, s, real, np.array(pool)))
                EXTRA.append(dict(item="C1", cell=f"{mode}{H}d", kind=kind, year=y, time=str(t[i])[:16], side=s, p0=round(p0, 3), pips=round(real, 1)))
            for y in YR:
                for grp in ("all", "CPI", "jobs", "FOMC"):
                    g = [r for r in res if r[0] == y and (grp == "all" or r[1] == grp)]
                    if not g: continue
                    draws = np.sum([rng.choice(r[5], DRAWS) for r in g], axis=0)
                    real = sum(r[4] for r in g)
                    add("C1" if grp == "all" else "C1-type", f"{mode} {H}d" + ("" if grp == "all" else " " + grp), y, len(g), real, draws,
                        pips=real, flagged=grp == "all", win=round(100 * np.mean([r[4] > 0 for r in g])))


# ---------------- C2
_ret = {}


def retrace(date, hm):
    """minute from which the news side is flat (full retrace), N if never."""
    key = (date, hm)
    if key not in _ret:
        r, p0, d, e = news(date, hm)
        if d == 0 or d * ((BO[e] if d > 0 else AO[e]) - p0) <= 0: _ret[key] = e
        else:
            k = first((lambda sl: BL[sl] <= p0) if d > 0 else (lambda sl: BH[sl] >= p0), e, N)
            _ret[key] = N if k is None else k + 1
    return _ret[key]


def bias_changes(evs):
    """evs: [(date, hm)] sorted -> [(minute, pos)] from START, and the minute array of positions."""
    pos = np.zeros(N, np.int8)
    es = [(news(*e), e) for e in evs]
    es = [(n, e) for n, e in es if n is not None]
    for k, (n, e) in enumerate(es):
        a = n[3]; b = es[k+1][0][3] if k + 1 < len(es) else N
        pos[a:min(retrace(*e), b)] = n[2]
    i0 = T.i0
    j = np.flatnonzero(np.diff(pos[i0:])) + 1 + i0
    return [(i0, int(pos[i0]))] + [(int(i), int(pos[i])) for i in j], pos


def period_total(ch, a, b):
    carried = a > START
    lo, hi = T.bounds(a, b)
    first_i = int(T.mk[lo-1]) if carried else T.i0
    last = int(T.mk[hi-1])
    start = [s for i, s in ch if i <= first_i][-1]
    return T.total(start, [(i, s) for i, s in ch if first_i < i <= last], a, b, carried)


def position_rows(item, cell, ch, draws=None, flagged=True, extra=None):
    segs = T.segments(ch); V = np.array([T.seg_value(s) for s in segs])
    for y, (a, b) in {**YR, "both": (START, CUT)}.items():
        m = T.measure(segs, V, a, b)
        kw = dict(per_month=m["per_month"], maxdd=m["maxdd"], trades=m["trades"], wo_best=m["wo_best"])
        if extra and y in extra: kw.update(extra[y])
        dr = draws.get(y, []) if draws else []
        add(item, cell, y, m["trades"], m["pips"], dr, pips=m["pips"], flagged=flagged and y != "both", **kw)
    for q, (a, b) in T.QS.items():
        m = T.measure(segs, V, a, b)
        EXTRA.append(dict(item=item, cell=cell + " quarter", year=q, pips=m["pips"], maxdd=m["maxdd"]))


def c2():
    real_ev = [(d, h) for _, d, h in EVENTS]
    ch, pos = bias_changes(real_ev)
    draws = {y: [] for y in YR}
    # fake releases: same year, weekday, clock
    spec, pools = [], {}
    for d, h in real_ev:
        x = pd.Timestamp(d)
        y = "y1" if x < YR["y2"][0] else "y2"
        key = (y, x.weekday(), h)
        if key not in pools:
            a, b = YR[y]
            a = a if y == "y2" else pd.Timestamp("2022-01-18")     # room for the pre-window release
            pools[key] = [str(z.date()) for z in pd.bdate_range(a, b - pd.Timedelta("1D"))
                          if z.weekday() == x.weekday() and str(z.date()) not in RDAYS and news(str(z.date()), h) is not None]
        spec.append(key)
    for n in range(DRAWS):
        used, ev = set(), []
        for key in spec:
            while True:
                d = pools[key][rng.integers(len(pools[key]))]
                if (d, key[2]) not in used: break
            used.add((d, key[2])); ev.append((d, key[2]))
        ev.sort(key=lambda e: e[0] + e[1])
        c, _ = bias_changes(ev)
        for y, (a, b) in YR.items(): draws[y].append(period_total(c, a, b))
    position_rows("C2", "news bias", ch, draws)
    r6 = T.states()
    position_rows("C2-ref", "price rule (20-day avg)", T.changes(*r6["R6"]), flagged=False)
    position_rows("C2-ref", "always long", T.changes(*r6["always_long"]), flagged=False)
    return pos, r6["R6"]


# ---------------- C3, C4
def side(s):
    if s > 0: return dict(o=BO, h=BH, l=BL, c=BC, inl=AL, mo=BO, mh=BH, ml=BL)
    return dict(o=-AO, h=-AL, l=-AH, c=-AC, inl=-BH, mo=-BO, mh=-BL, ml=-BH)


SD = {1: side(1), -1: side(-1)}


def react(a, b, L, s, X):
    """level L (real price), side s, window [a,b). -> (bounce 1/0/None, touch minute, trade pips or None)."""
    S = SD[s]; L = s * L; x = X * PIP
    k = first(lambda sl: S["ml"][sl] <= L, a, b)
    if k is None: return None, None, None
    bad = first(lambda sl: S["ml"][sl] <= L - x + 1e-9, k, N)
    good = first(lambda sl: S["mh"][sl] >= L + x - 1e-9, k + 1, N)
    bounce = None if bad is None and good is None else int(bad is None or (good is not None and good < bad))
    j = first(lambda sl: S["inl"][sl] <= L, a, b)
    pips = None
    if j is not None:
        ks = first(lambda sl: S["l"][sl] <= L - x + 1e-9, j, N)
        kt = first(lambda sl: S["h"][sl] >= L + x - 1e-9, j + 1, N)
        if ks is not None and (kt is None or ks <= kt): pips = (min(S["o"][ks], L - x) - L) / PIP - COST if ks > j else -X - COST
        elif kt is not None: pips = X - COST
        else: pips = (S["c"][N-1] - L) / PIP - COST
    return bounce, k, pips


def levels_test(item, events, X):
    """events: [(label, year, result, pool results)] result = (bounce, touch, pips)."""
    for y in YR:
        g = []
        for ev in events:
            res, pools = ev
            if res[0] is None or year_of(res[1]) != y: continue
            pool = [p for p in pools if p[0] is not None and year_of(p[1]) == y]
            if not pool or (res[2] is not None and not any(p[2] is not None for p in pool)):
                EXTRA.append(dict(item=item, cell=f"bounce {X} dropped: no random twin", year=y))
                continue
            g.append((res, pool))
        rate = 100 * np.mean([r[0] for r, _ in g])
        draws = 100 * np.mean([rng.choice(np.array([p[0] for p in pool]), DRAWS) for _, pool in g], axis=0)
        pips = [r[2] for r, _ in g if r[2] is not None]
        rp = np.sum([rng.choice(np.array([p[2] for p in pool if p[2] is not None]), DRAWS) for r, pool in g if r[2] is not None], axis=0)
        add(item, f"bounce {X}", y, len(g), rate, draws, unit="% bounce", pips=sum(pips), per_trade=round(float(np.mean(pips)), 1),
            rand_pips=round(float(rp.mean())), pips_p=round(float((rp >= sum(pips) - 1e-9).mean()), 3))


H, L_, C_, O_ = (DAYS[k].values for k in "hlco")
RNG20 = pd.Series(H - L_).rolling(20).mean().shift(1).values
LARGE = []
for i in range(len(DAYS) - 1):
    if H[i] - L_[i] >= 1.5 * RNG20[i]:
        s = int(np.sign(C_[i] - O_[i])); lv = (H[i] + L_[i]) / 2
        if s and s * (C_[i] - lv) > 0:
            LARGE.append(dict(i=i, s=s, L=lv, far=L_[i] if s > 0 else H[i],
                              a=int(DAYS.lo[i+1]), b=int(DAYS.hi[min(i + 5, len(DAYS) - 1)])))


def c3():
    for X in (20, 40):
        ev = []
        for g in LARGE:
            i, s = g["i"], g["s"]
            if g["b"] <= T.i0: continue
            dist = s * (C_[i] - g["L"])
            res = react(g["a"], g["b"], g["L"], s, X)
            pool = [react(int(DAYS.lo[j+1]), int(DAYS.hi[min(j + 5, len(DAYS) - 1)]), C_[j] - s * dist, s, X)
                    for j in range(len(DAYS) - 1) if j != i and DAYS.hi[min(j + 5, len(DAYS) - 1)] > T.i0]
            ev.append((res, pool))
        levels_test("C3", ev, X)


def weeks():
    wk = DAYS.date.dt.to_period("W-SUN")
    W = DAYS.groupby(wk.values).agg(lo=("lo", "first"), hi=("hi", "last"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    out = []
    for n in range(1, len(W)):
        p, c = W.iloc[n-1], W.iloc[n]
        H_, Lw, Cw = p.h, p.l, p.c; P = (H_ + Lw + Cw) / 3
        lv = [Lw - 2 * (H_ - P), P - (H_ - Lw), 2 * P - H_, P, 2 * P - Lw, P + (H_ - Lw), H_ + 2 * (P - Lw)]   # S3..R3
        assert all(np.diff(lv) >= -1e-9)
        out.append(dict(a=int(c.lo), b=int(c.hi), o=c.o, lv=lv))
    return out


WEEKS = weeks()


def c4():
    for X in (20, 40):
        ev = []
        live = [w for w in WEEKS if w["b"] > T.i0]
        for w in live:
            for L in w["lv"]:
                s = 1 if w["o"] > L else -1
                res = react(w["a"], w["b"], L, s, X)
                if res[0] is None: continue
                pool = [react(v["a"], v["b"], v["o"] + (L - w["o"]), s, X) for v in live if v is not w]
                ev.append((res, pool))
        levels_test("C4", ev, X)


# ---------------- C5
def fred(name):
    d = pd.read_csv(HERE / f"data/{name}.csv", parse_dates=["observation_date"]).dropna()
    s = d.set_index("observation_date")[name].astype(float)
    assert s.index.max() < CUT
    return s


def c5():
    cache = {}

    def nxt(d):
        if d not in cache:
            e = idx(utc(d, "18:00")); x = idx(utc(str(np.busday_offset(d.date(), 1, roll="forward")), "16:55"))
            cache[d] = None if e >= N or x <= e or year_of(e) is None else (year_of(e), trade(e, x, -1), float((BO[min(x, N-1)] - BO[e]) / PIP))
        return cache[d]

    fx = pd.Series(DAYS.c.values, index=pd.DatetimeIndex(DAYS.date)).diff() / PIP
    for name in ("SP500", "NIKKEI225"):
        r = fred(name).pct_change().dropna()
        for y, (a, b) in YR.items():
            z = pd.concat([r.loc[a:b - pd.Timedelta("1D")], fx], axis=1, join="inner").dropna()
            EXTRA.append(dict(item="C5", cell=name + " same-day correlation (not tradeable)", year=y, pips=round(float(z.corr().iloc[0, 1]), 2)))
        for th in (0.01, 0.02):
            res = [(d, nxt(d)) for d in r.index[r <= -th]]
            res = [(d, v) for d, v in res if v]
            for y, (a, b) in YR.items():
                g = [(d, v) for d, v in res if v[0] == y]
                pools = [np.array([nxt(z)[1] for z in pd.bdate_range(a - pd.Timedelta("1D"), b) if z.weekday() == d.weekday() and nxt(z) and nxt(z)[0] == y]) for d, _ in g]
                draws = np.sum([rng.choice(p, DRAWS) for p in pools], axis=0) if g else []
                real = sum(v[1] for _, v in g)
                add("C5", f"{name} <= -{int(th*100)}%", y, len(g), real, draws, pips=real,
                    win=round(100 * np.mean([v[1] > 0 for _, v in g])) if g else None,
                    yen_up=round(100 * np.mean([v[2] < 0 for _, v in g])) if g else None)


# ---------------- C6
def c6():
    s = fred("DFII10"); m = s.rolling(20).mean(); x = s - m
    sig = pd.Series(np.where(x.abs() < 1e-9, 0, np.sign(x)), index=s.index)[m.notna()]
    end = DB["end"]
    day = pd.DatetimeIndex(end).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None).normalize()
    k = sig.index.searchsorted(day, side="left") - 1
    assert (sig.index[k[k >= 0]] < day[k >= 0]).all()
    st = np.where(k >= 0, sig.values[np.clip(k, 0, None)], 0).astype(int)
    ch = T.changes(end, st)
    segs = T.segments(ch); V = np.array([T.seg_value(s_) for s_ in segs]); E = V.sum(0)
    draws, extra = {}, {}
    for y, (a, b) in YR.items():
        lo, hi = T.bounds(a, b)
        real = E[hi-1] - (E[lo-1] if lo else 0)
        # same control as big_trend: the same changes at random daily closes
        carried = a > START
        first_i = int(T.mk[lo-1]) if carried else T.i0
        cand = T.fillmin(end[end > np.datetime64(START)]); cand = cand[(cand > first_i) & (cand <= int(T.mk[hi-1]))]
        start = [p for i, p in ch if i <= first_i][-1]
        seq = [p for i, p in ch if first_i < i <= int(T.mk[hi-1])]
        draws[y] = [T.total(start, list(zip(np.sort(rng.choice(cand, len(seq), replace=False)), seq)), a, b, carried) for _ in range(DRAWS)]
        c = T.controls(end, ch, a, b, real, np.random.default_rng(1))
        extra[y] = dict(shift_p=c["shift_p"])
    position_rows("C6", "real yield 20-day", ch, draws, extra=extra)


# ---------------- C7, C8
def day_table():
    d = DAYS.copy()
    d["range"] = (d.h - d.l) / PIP
    d["buy"] = (BC[d.hi.values - 1] - AO[d.lo.values]) / PIP - COST
    d["eff"] = np.abs(d.c - d.o) / (d.h - d.l)
    d["next"] = np.sign(d.c - d.o) * (d.c.shift(-1) - d.c) / PIP
    mo = d.date.dt.to_period("M")
    d["rank"] = d.groupby(mo).cumcount()
    d["rrank"] = d.groupby(mo).cumcount(ascending=False)
    d["mins"] = d.hi - d.lo
    d["year"] = [("y1" if x < YR["y2"][0] else "y2") if x >= START else "" for x in d.date]
    return d


def subset(item, cell, pool, sel, col, y, lower=False, flagged=True, agg="mean", unit="pips"):
    v = pool[col].values.astype(float); m = sel.values & ~np.isnan(v)
    n = int(m.sum()); v2 = v[~np.isnan(v)]
    fn = np.sum if agg == "sum" else np.mean
    real = fn(v[m])
    draws = [fn(rng.choice(v2, n, replace=False)) for _ in range(DRAWS)]
    trade_ = col in ("buy", "next")
    add(item, cell, y, n, real, draws, lower=lower, unit=unit, flagged=flagged, pips=float(np.sum(v[m])) if trade_ else None,
        other_days=round(float(np.mean(v[~sel.values & ~np.isnan(v)])), 3))


def c7():
    d = day_table()
    for y in YR:
        p = d[d.year == y]
        for name, sel in (("last 3 days", p.rrank < 3), ("first 3 days", p["rank"] < 3)):
            subset("C7", name + " range", p, sel, "range", y)
            subset("C7", name + " buy", p, sel, "buy", y)
    # London 16:00 fix
    rows = []
    for r in d[d.year != ""].itertuples():
        a, b, c = (idx(utc(r.date, h, "Europe/London")) for h in ("15:00", "16:00", "17:00"))
        if c >= N or r.mins < 600: continue
        rows.append(dict(year=r.year, last=r.rrank == 0, pre_abs=abs(BO[b] - BO[a]) / PIP, post_abs=abs(BO[c] - BO[b]) / PIP,
                         pre_buy=(BO[b] - AO[a]) / PIP - COST, post_buy=(BO[c] - AO[b]) / PIP - COST))
    f = pd.DataFrame(rows)
    f["buy"] = 0.0
    for y in YR:
        p = f[f.year == y]
        for half in ("pre", "post"):
            subset("C7", f"fix {half} abs move", p, p["last"], f"{half}_abs", y)
            v = p[f"{half}_buy"].values; m = p["last"].values
            draws = [rng.choice(v, m.sum(), replace=False).mean() for _ in range(DRAWS)]
            add("C7", f"fix {half} buy", y, int(m.sum()), v[m].mean(), draws, pips=v[m].sum(), other_days=round(float(v[~m].mean()), 2))


def c8():
    hol = set(("2022-02-21 2022-05-30 2022-06-20 2022-07-04 2022-09-05 2022-10-10 2022-11-11 2022-11-24 2022-12-26 2023-01-02 "
               "2023-01-16 2023-02-20 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-10-09 2023-11-10 2023-11-23 2023-12-25 "
               "2024-01-15").split())
    d = day_table(); d = d[(d.mins >= 600) & (d.year != "")].reset_index(drop=True)
    d["hol"] = [str(x.date()) in hol for x in d.date]
    for y in YR:
        g = d[(d.year == y) & d.hol]; rest = d[(d.year == y) & ~d.hol]
        for cell, col, unit in (("range", "range", "pips"), ("efficiency", "eff", "ratio"), ("next day in same direction", "next", "pips")):
            gg = g.dropna(subset=[col])
            pools = [rest[rest.date.dt.weekday == x.weekday()][col].dropna().values for x in gg.date]
            draws = np.mean([rng.choice(p, DRAWS) for p in pools], axis=0)
            add("C8", cell, y, len(gg), gg[col].mean(), draws, lower=True, unit=unit,
                pips=gg[col].sum() if col == "next" else None, other_days=round(float(rest[col].mean()), 3))


# ---------------- C9
def c9(P2, r6):
    end, st = r6
    j = np.searchsorted(end, t - MIN, side="right") - 1
    R6 = np.where(j >= 0, st[np.clip(j, 0, None)], 0)
    allow = np.where(P2 == R6, P2, 0).astype(np.int8)
    chg = np.flatnonzero(np.diff(P2)) + 1
    inv = lambda m: int(chg[np.searchsorted(chg, m, side="right")]) if np.searchsorted(chg, m, side="right") < len(chg) else N
    inl = {1: AL, -1: -BH}; inc = {1: AC, -1: -BC}; ino = {1: AO, -1: -BO}
    orders = []

    def order(a, b, s, L, stopbase, what):
        a = max(a, T.i0, 1)
        if a >= b: return
        sl = slice(a, b)
        m = (inl[s][sl] <= s * L) & (inc[s][a-1:b-1] > s * L) & (allow[sl] == s)
        if m.any():
            k = a + int(np.argmax(m))
            spread = max(AC[k-1] - BC[k-1], 0.4 * PIP)
            fill = min(s * L, ino[s][k]); stop = s * stopbase - (spread + PIP)
            if fill > stop: orders.append((k, s, fill, stop, what))

    for g in LARGE:
        order(g["a"], g["b"], g["s"], g["L"], g["far"], "large50")
    for w in WEEKS:
        for n, L in enumerate(w["lv"]):
            if n > 0: order(w["a"], w["b"], 1, L, w["lv"][n-1], "pivot")
            if n < 6: order(w["a"], w["b"], -1, L, w["lv"][n+1], "pivot")
    orders.sort(key=lambda o: o[0])

    def walk(k, s, fill, stop, tg, market):
        """fill, stop in side units. -> (exit minute, exit px side units, how)"""
        S = SD[s]; z = inv(k); top = fill + tg * PIP
        ks = first(lambda sl: S["l"][sl] <= stop, k, min(z, N))
        kt = first(lambda sl: S["h"][sl] >= top - 1e-9, k if market else k + 1, min(z, N))
        if ks is not None and (kt is None or ks <= kt): return ks, (min(S["o"][ks], stop) if ks > k else stop), "stop"
        if kt is not None: return kt, top, "target"
        if z < N: return z, S["o"][z], "invalid"
        return N, S["c"][N-1], "end"

    pools = {(y, s): np.flatnonzero((allow == s) & (t >= np.datetime64(a)) & (t < np.datetime64(b))) for y, (a, b) in YR.items() for s in (1, -1)}
    share = {y: {s: round(100 * len(pools[y, s]) / ((t >= np.datetime64(a)) & (t < np.datetime64(b))).sum()) for s in (1, -1)} for y, (a, b) in YR.items()}
    print("C9 allowed side share of minutes:", share, "orders touched:", len(orders))
    for tg in (100, 200):
        segs, info, busy = [], [], -1
        for k, s, fill, stop, what in orders:
            if k <= busy: continue
            x, ex, how = walk(k, s, fill, stop, tg, False)
            busy = x
            segs.append((s, k, s * fill, x, s * ex)); info.append((what, how, (ex - fill) / PIP - COST, (fill - stop) / PIP))
        V = np.array([T.seg_value(q) for q in segs])
        for (s, k, px, x, ex), (what, how, p, sd) in zip(segs, info):
            EXTRA.append(dict(item="C9", cell=f"target {tg} {what} {how}", year=year_of(k), time=str(t[k])[:16], side=s, p0=round(px, 3),
                              pips=round(p, 1), stop_pips=round(sd)))
        for y, (a, b) in {**YR, "both": (START, CUT)}.items():
            m = T.measure(segs, V, a, b)
            sel = [n for n, q in enumerate(segs) if a <= pd.Timestamp(t[q[1]]) < b]
            draws = []
            if y != "both":
                tot = np.zeros(DRAWS)
                for n in sel:
                    s, k, px, x, ex = segs[n]; dist = info[n][3] * PIP
                    cand = rng.choice(pools[y, s], 250)
                    res = []
                    for c in cand:
                        fill = ino[s][c]; xx, e2, _ = walk(int(c), s, fill, fill - dist, tg, True)
                        res.append((e2 - fill) / PIP - COST)
                    tot += rng.choice(np.array(res), DRAWS)
                draws = tot
            pn = [info[n][2] for n in sel]
            add("C9", f"target {tg}", y, len(sel), sum(pn), draws, pips=sum(pn), flagged=y != "both",
                per_week=round(len(sel) / ((b - a).days / 7), 2), per_month=m["per_month"], maxdd=m["maxdd"], equity=m["pips"],
                win=round(100 * np.mean([p > 0 for p in pn])), wo_best=round(sum(pn) - max(pn)),
                stops=sum(info[n][1] == "stop" for n in sel), targets=sum(info[n][1] == "target" for n in sel),
                invalid=sum(info[n][1] == "invalid" for n in sel), stop_med=round(float(np.median([info[n][3] for n in sel]))),
                large=sum(info[n][0] == "large50" for n in sel))
        for q, (a, b) in T.QS.items():
            m = T.measure(segs, V, a, b)
            EXTRA.append(dict(item="C9", cell=f"target {tg} quarter", year=q, pips=m["pips"], maxdd=m["maxdd"]))


def main():
    pd.set_option("display.width", 300); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 40)
    ev = []
    for kind, d, h in EVENTS:      # sanity: size of the release half hour
        n = news(d, h); r = utc(d, h)
        if n is None:
            print("no prices at release, skipped:", kind, d); continue
        base = n[1]
        sl = slice(idx(r), idx(r + 30 * MIN))
        ev.append(dict(kind=kind, date=d, p0=round(base, 3), dir=n[2], range30=round((BH[sl].max() - BL[sl].min()) / PIP)))
    ev = pd.DataFrame(ev); ev.to_csv(HERE / "tables/events.csv", index=False)
    print("events", ev.groupby("kind").size().to_dict(), "median 30-min range", ev.groupby("kind").range30.median().to_dict())
    print("large days", len(LARGE))
    c1(); print("C1 done", flush=True)
    P2, r6 = c2(); print("C2 done", flush=True)
    c3(); c4(); print("C3 C4 done", flush=True)
    c5(); c6(); c7(); c8(); print("C5-8 done", flush=True)
    c9(P2, r6)
    R = pd.DataFrame(ROWS)
    fl = []
    for (item, cell), g in R[R.flaggable & R.year.isin(["y1", "y2"])].groupby(["item", "cell"], sort=False):
        beat = [(r.real < r.rand_mean) if r.lower else (r.real > r.rand_mean) for r in g.itertuples()]
        trade_ = g.pips.notna().all() and item != "C8"
        flag = len(g) == 2 and all(beat) and (not trade_ or bool((g.pips.astype(float) > 0).all()))
        fl.append(dict(item=item, cell=cell, flag=flag, strict=flag and bool((g.p <= .05).all()), pmax=g.p.max()))
    F = pd.DataFrame(fl)
    R.to_csv(HERE / "tables/results.csv", index=False)
    F.to_csv(HERE / "tables/flags.csv", index=False)
    pd.DataFrame(EXTRA).to_csv(HERE / "tables/detail.csv", index=False)
    for item, g in R.groupby("item", sort=False):
        print("==", item); print(g.drop(columns=["item", "flaggable"]).dropna(axis=1, how="all").to_string(index=False))
    print("cells", len(F), "flagged", int(F.flag.sum()), "strict", int(F.strict.sum())); print(F.to_string(index=False))
    X = pd.DataFrame(EXTRA)
    for it in ("C2", "C2-ref", "C6", "C9"):
        q = X[(X["item"] == it) & X.cell.str.endswith("quarter")]
        print(q.pivot(index="cell", columns="year", values="pips").to_string())
    print(X[X.cell.str.contains("correlation")][["cell", "year", "pips"]].to_string(index=False))


if __name__ == "__main__":
    main()
