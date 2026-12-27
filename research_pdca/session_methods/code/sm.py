"""python -B sm.py <scratch dir>   (rules: ../PLAN.md). EXPERIMENT. Data < 2024-02-01 (own.load)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "trader_rules/code"))
import rules as R                       # loader, strict walker (Table, M)
import own
from own import PIP
import numpy as np, pandas as pd

COSTS, DRAWS, MIN, H9 = (0.0, 0.5, 1.0), 1000, np.timedelta64(1, "m"), pd.Timedelta("9h")
FAR = 1e9


def nxt(cond):
    """first index >= i where cond is true, else N."""
    N = len(cond)
    a = np.where(cond, np.arange(N), N)
    return np.r_[np.minimum.accumulate(a[::-1])[::-1], N]


def resample(m, rule):
    g = m.groupby(m.t.dt.floor(rule)).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    d = {k: g[k].values.astype(float) for k in "ohlc"}
    d["start"] = g.index.values.astype("datetime64[ns]")
    d["end"] = d["start"] + pd.Timedelta(rule).to_timedelta64()
    return d


class W(R.M):
    def __init__(self):
        super().__init__()
        m = self.D.m
        self.F = {"M3": resample(m, "3min"), "M5": resample(m, "5min"), "M15": resample(m, "15min")}
        self.DB = self.W.B[True]["D"]
        self.jst = pd.DatetimeIndex(self.t) + H9
        dates = self.jst.normalize().unique()
        self.dates = [d for d in dates if d.weekday() < 5 and own.YEARS[1][0] <= d < own.CUT]
        self.bidm = [m["Bid" + k].values.astype(float) for k in ("Open", "High", "Low", "Close")]

    def ix(self, when_utc):
        return int(np.searchsorted(self.t, np.datetime64(when_utc, "ns")))

    def jt(self, d, hhmm):              # JST clock time of JST date d -> UTC
        return d + pd.Timedelta(hhmm + ":00") - H9

    def london(self, d, hour):
        return (d + pd.Timedelta(hours=hour)).tz_localize("Europe/London").tz_convert("UTC").tz_localize(None)

    def ny17(self, d):
        return (d + pd.Timedelta("17h")).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)

    # ---- exit with fixed levels and a time limit (buy form, mirrored for sells)
    def walk_t(self, s, i, stop, tg, E):
        X = self.S[s]; N = self.N
        i = np.asarray(i, np.int64)
        stop, tg, E = (np.broadcast_to(v, i.shape) for v in (stop, tg, E))
        ks = X["low"].first_le(i, stop); kt = X["high"].first_le(i, -tg)
        lim = np.minimum(E, N)
        hs = (ks <= kt) & (ks < lim); ht = (~hs) & (kt < lim)
        k = np.where(E < N, E, N - 1)
        ex = np.where(E < N, X["o"][k], X["c"][N - 1])
        ex = np.where(hs, np.minimum(X["o"][np.minimum(ks, N - 1)], stop), ex)
        t = np.minimum(kt, N - 1)
        ex = np.where(ht, np.where(kt == i, np.maximum(X["o"][t], tg), tg), ex)
        k = np.where(hs, ks, np.where(ht, kt, k))
        return (ex - X["fill"][i]) / PIP, k


# ---------------- candidates. side s, fill minute i, fixed stop/target in mirrored (buy form) price, end index E
def row(w, s, i, stop, tg, E=None, **kw):
    return dict(s=s, i=int(i), stop=stop, tg=tg, E=w.N if E is None else int(E), **kw)


def box(w, d, a, b):
    i, j = w.ix(w.jt(d, a)), w.ix(w.jt(d, b))
    if j - i < 60: return None
    return w.bidm[1][i:j].max(), w.bidm[2][i:j].min()


def first_close_beyond(w, s, level_mirrored, a, b):
    """first minute in [a,b) whose bid close is beyond the level (mirrored). None if none."""
    hit = np.flatnonzero(w.S[s]["bc"][a:b] > level_mirrored)
    return a + int(hit[0]) if len(hit) else None


def s1(w, mid):
    out = []; F = w.F["M15"]
    for d in w.dates:
        bx = box(w, d, "09:00", "15:00")
        if not bx: continue
        hi, lo = bx
        a, b = w.london(d, 8), w.london(d, 17)
        j0, j1 = np.searchsorted(F["start"], np.datetime64(a, "ns")), np.searchsorted(F["start"], np.datetime64(b, "ns"))
        for j in range(j0, j1):
            c = F["c"][j]
            if c > hi or c < lo:
                s = 1 if c > hi else -1
                i = w.ix(F["end"][j]); E = w.ix(b)
                if i < E and i < w.N:
                    stop = s * (hi + lo) / 2 if mid else (lo if s > 0 else -hi)
                    if w.S[s]["fill"][i] > stop and w.S[s]["o"][i] > stop:
                        out.append(row(w, s, i, stop, FAR, E, hi=hi, lo=lo, sig=i - 1, box0=w.ix(w.jt(d, "09:00")), box1=w.ix(w.jt(d, "15:00"))))
                break
    return pd.DataFrame(out)


def breaks(w, boxa, boxb, both, dist):
    """box -> first 1m close beyond from 15:00 to 24:00 JST. dist(width) -> (stop, target) in price."""
    out = []
    for d in w.dates:
        bx = box(w, d, boxa, boxb)
        if not bx: continue
        hi, lo = bx
        a, E = w.ix(w.jt(d, "15:00")), w.ix(w.jt(d, "24:00"))
        found = []
        for s in (1, -1):
            u = first_close_beyond(w, s, hi if s > 0 else -lo, a, E)
            if u is not None and u + 1 < E: found.append((u, s))
        found.sort()
        for u, s in (found if both else found[:1]):
            i = u + 1; sd, td = dist(hi - lo); px = w.S[s]["fill"][i]
            out.append(row(w, s, i, px - sd, px + td, E, hi=hi, lo=lo, sig=u, box0=w.ix(w.jt(d, boxa)), box1=w.ix(w.jt(d, boxb))))
    return pd.DataFrame(out)


def s4(w):
    out = []; F = w.F["M3"]
    for d in w.dates:
        j = int(np.searchsorted(F["start"], np.datetime64(w.jt(d, "09:54"), "ns")))
        if j >= len(F["c"]) or F["start"][j] != np.datetime64(w.jt(d, "09:54"), "ns"): continue
        mh, ml = F["h"][j], F["l"][j]
        t0 = w.ix(w.jt(d, "09:00"))
        for k in range(9):
            cp = w.jt(d, "10:30") + pd.Timedelta(minutes=15 * k)
            q = int(np.searchsorted(F["end"], np.datetime64(cp, "ns"), side="right")) - 1
            s = 1 if F["l"][q] > mh else -1 if F["h"][q] < ml else 0
            if not s: continue
            i = w.ix(cp); E = w.ix(w.ny17(d))
            if i < E and i < w.N and i > t0:
                th, tl = w.bidm[1][t0:i].max(), w.bidm[2][t0:i].min()
                stop = tl if s > 0 else -th
                px = w.S[s]["fill"][i]
                if px > stop:
                    out.append(row(w, s, i, stop, px + 1.5 * (px - stop), E, hi=mh, lo=ml, sig=i - 1,
                                   box0=w.ix(w.jt(d, "09:54")), box1=w.ix(w.jt(d, "09:57"))))
            break
    return pd.DataFrame(out)


# ---- Bollinger
def bands(w, tf, s):
    F = w.F[tf]; c = pd.Series(s * F["c"])
    ma = c.rolling(20).mean().values; sd = c.rolling(20).std(ddof=0).values
    j = np.searchsorted(F["end"], w.t, side="right") - 1          # last closed frame bar at each minute open
    per = lambda v: np.where(j >= 0, v[np.clip(j, 0, None)], np.nan)
    return F, c.values, ma, sd, j, per


def bollinger(w, tf):
    """returns per-side exit machinery: next stop minute, next target minute, levels, and pool-validity."""
    out = {}
    for s in (1, -1):
        F, c, ma, sd, j, per = bands(w, tf, s)
        X = w.S[s]
        mid, u1, u2 = per(ma), per(ma + sd), per(ma + 2 * sd)
        ks = nxt(X["l"] <= mid); kt = nxt(X["h"] >= u2)
        # S6: exit on a frame close back inside 1 sigma -> first minute open after that bar
        inside = c < ma + sd
        first_min = np.searchsorted(w.t, F["end"])
        nb = nxt(inside)                                            # next such frame bar
        out[s] = dict(F=F, c=c, ma=ma, sd=sd, j=j, mid=mid, u1=u1, u2=u2, ks=ks, kt=kt, nb=nb, first_min=first_min,
                      prevc=per(c))
    return out


def walk_bb(w, B, s, i, kind):
    b = B[s]; X = w.S[s]; N = w.N
    i = np.asarray(i, np.int64)
    ks = b["ks"][i]
    if kind == "s5":
        kt = b["kt"][i]
        hs = (ks <= kt) & (ks < N); ht = (~hs) & (kt < N)
    else:                       # first frame bar closing at/after minute i's bar
        jj = np.clip(b["j"][i] + 1, 0, len(b["c"]) - 1)
        nb = b["nb"][jj]
        fm = np.r_[b["first_min"], N]
        kt = fm[np.minimum(nb, len(b["first_min"]))]
        hs = ks < np.minimum(kt, N); ht = (~hs) & (kt < N)
    k = np.full(i.shape, N - 1)
    ex = np.full(i.shape, X["c"][N - 1])
    a = np.minimum(ks, N - 1); t = np.minimum(kt, N - 1)
    ex = np.where(hs, np.minimum(X["o"][a], b["mid"][a]), ex); k = np.where(hs, ks, k)
    if kind == "s5":
        ex = np.where(ht, np.where(kt == i, np.maximum(X["o"][t], b["u2"][t]), b["u2"][t]), ex)
    else:
        ex = np.where(ht, X["o"][t], ex)
    k = np.where(ht, kt, k)
    return (ex - X["fill"][i]) / PIP, k


def bb_signals(w, B, tf, kind):
    rows = []
    for s in (1, -1):
        b = B[s]; c, ma, sd = b["c"], b["ma"], b["sd"]; n = len(c)
        if kind == "s6":
            width = pd.Series(4 * sd)
            sq = (width <= width.rolling(100).quantile(0.2)).values
        armed = False if kind == "s5" else -999
        for j in range(20, n):
            if kind == "s5":
                if c[j] < ma[j]: armed = True; continue
                if not (armed and c[j] >= ma[j] + sd[j]): continue
                armed = False
            else:
                if sq[j]: armed = j
                if not (j - armed <= 20 and c[j] > ma[j] + 2 * sd[j]):
                    # a close outside the other band also uses up the squeeze
                    if j - armed <= 20 and c[j] < ma[j] - 2 * sd[j]: armed = -999
                    continue
                armed = -999
            i = int(b["first_min"][j])
            if i >= w.N or not w.year[i]: continue
            px = w.S[s]["fill"][i]
            if not px > b["mid"][i]: continue
            if kind == "s5" and not px < b["u2"][i]: continue
            rows.append(dict(s=s, i=i, sig=i - 1, j=j, stop=b["mid"][i], tg=b["u2"][i] if kind == "s5" else np.nan, E=w.N))
    d = pd.DataFrame(rows).sort_values("i", kind="stable").reset_index(drop=True)
    p = np.zeros(len(d)); k = np.zeros(len(d), int)
    for s in (1, -1):
        m = (d.s == s).values
        p[m], k[m] = walk_bb(w, B, s, d.i.values[m], kind)
    keep, busy = [], -1
    for n_, i in enumerate(d.i.values):
        if i > busy: keep.append(n_); busy = k[n_]
    out = d.iloc[keep].copy(); out["pips0"] = p[keep]; out["x"] = k[keep]
    return out.reset_index(drop=True)


# ---- levels
def level_events(w):
    """first 1m close beyond: previous day's extreme, latest confirmed daily swing."""
    B = w.DB; ev = []
    st = np.searchsorted(w.t, B["start"]); en = np.searchsorted(w.t, B["end"])
    for s in (1, -1):
        b = own.mirror(B, s); h = b["h"]; n = len(h)
        for j in range(1, n):
            a, z = st[j], en[j]
            u = first_close_beyond(w, s, h[j - 1], a, z) if z > a else None
            if u is not None:
                ev.append(dict(s=s, u=u, level=h[j - 1], kind="day", other=b["l"][j - 1], born=j - 1))
        piv = [p for p in range(5, n - 5) if h[p] > h[p-5:p].max() and h[p] >= h[p+1:p+6].max()]
        low = [p for p in range(5, n - 5) if b["l"][p] < b["l"][p-5:p].min() and b["l"][p] <= b["l"][p+1:p+6].min()]
        for q, p in enumerate(piv):
            a = int(st[p + 6]) if p + 6 < n else w.N
            z = int(st[piv[q + 1] + 6]) if q + 1 < len(piv) and piv[q + 1] + 6 < n else w.N   # replaced by a newer swing
            u = first_close_beyond(w, s, h[p], a, z) if z > a else None
            if u is None: continue
            j = int(np.searchsorted(st, u, side="right")) - 1
            known = [x for x in low if x + 5 < j]
            if known:
                ev.append(dict(s=s, u=u, level=h[p], kind="swing", other=b["l"][known[-1]], born=p))
    e = pd.DataFrame(ev).sort_values(["u", "kind"], kind="stable").drop_duplicates(["u", "s"]).reset_index(drop=True)
    return e


def s7(w, ev, sp, tp):
    out = []
    for e in ev.itertuples():
        i = e.u + 1
        if i >= w.N or not w.year[i]: continue
        px = w.S[e.s]["fill"][i]
        out.append(row(w, e.s, i, px - sp * PIP, px + tp * PIP, sig=e.u, level=e.level, kind=e.kind, born=e.born))
    return pd.DataFrame(out)


def s7r(w, ev):
    out = []; F = w.F["M5"]
    for e in ev.itertuples():
        s = -e.s                                    # trade side: against the break
        j = int(np.searchsorted(F["end"], w.t[e.u] + MIN))
        while j < len(F["c"]) and F["end"][j] <= w.t[e.u] + np.timedelta64(61, "m"):
            if e.s * F["c"][j] < e.level:
                i = w.ix(F["end"][j])
                if i < w.N and w.year[i]:
                    X = w.S[s]; u = i - 1
                    ext = (w.bidm[1] if e.s > 0 else w.bidm[2])[e.u:i]
                    spike = e.s * (ext.max() if e.s > 0 else ext.min())          # break-side mirrored extreme
                    stop = -spike - (X["spread"][u] + PIP)                        # in trade-side mirrored price
                    mid = -(e.level + e.other) / 2                                # e.level/other are break-side mirrored
                    px = X["fill"][i]
                    if stop < px < mid:
                        out.append(row(w, s, i, stop, mid, sig=u, level=s * -e.level, kind=e.kind, born=e.born, brk=e.u,
                                       other=s * -e.other))
                break
            j += 1
    return pd.DataFrame(out).sort_values("i").reset_index(drop=True)


def fixed(w, d):
    d = d.sort_values("i", kind="stable").reset_index(drop=True)
    p = np.zeros(len(d)); k = np.zeros(len(d), int)
    for s in (1, -1):
        m = (d.s == s).values
        p[m], k[m] = w.walk_t(s, d.i.values[m], d.stop.values[m], d.tg.values[m], d.E.values[m])
    d["pips0"] = p; d["x"] = k
    return d


def finish(w, d):
    d = d[w.year[d.i.values] > 0].copy()
    d["year"] = w.year[d.i.values]
    d["px"] = [w.S[s]["fill"][i] for s, i in zip(d.s, d.i)]
    d["time"] = w.t[d.i.values]; d["exit_time"] = w.t[d.x.values]
    # daily trend: last closed daily close vs its 20-day SMA
    c = pd.Series(w.DB["c"]); sign = np.sign(c - c.rolling(20).mean()).values
    j = np.searchsorted(w.DB["end"], d.time.values, side="right") - 1
    d["trend_ok"] = sign[j] == d.s.values
    return d.reset_index(drop=True)


# ---------------- matched random
def random(w, d, mode, B=None):
    rng = np.random.default_rng(3)
    P = np.zeros((len(d), DRAWS))
    for s in (1, -1):
        rows = np.flatnonzero((d.s == s).values)
        if not len(rows): continue
        valid = np.ones(w.N, bool)
        if mode in ("s5", "s6"):
            X = w.S[s]; b = B[s]
            valid = X["fill"] > b["mid"]
            valid &= X["fill"] < b["u2"] if mode == "s5" else b["prevc"] >= b["u1"]
        cache = {}
        R_ = np.zeros((len(rows), DRAWS), np.int64)
        for n, r in enumerate(rows):
            key = (d.year.values[r], w.hour[d.i.values[r]])
            if key not in cache:
                cache[key] = np.flatnonzero((w.year == key[0]) & (w.hour == key[1]) & valid)
            R_[n] = cache[key][rng.integers(len(cache[key]), size=DRAWS)]
        i = R_.ravel()
        if mode in ("s5", "s6"):
            p, _ = walk_bb(w, B, s, i, mode)
        else:
            px = w.S[s]["fill"][i]
            sd = (d.px - d.stop).values[rows].repeat(DRAWS)
            td = (d.tg - d.px).values[rows].repeat(DRAWS)
            if d.E.values[rows[0]] < w.N:          # same clock-time exit on the random minute's own session date
                E = end_for(w, d.attrs["end"], i)
            else:
                E = np.full(i.shape, w.N)
            p, _ = w.walk_t(s, i, px - sd, px + td, E)
            p = np.where(E > i, p, (w.S[s]["o"][i] - px) / PIP)
        P[rows] = p.reshape(-1, DRAWS)
    return P


_END = {}


def end_for(w, how, i):
    """time-exit index for any minute i: the next occurrence of the session's closing time after it."""
    if how not in _END:
        days = pd.date_range("2022-02-01", "2024-02-10")
        if how == "london": ends = [w.london(d, 17) for d in days]
        elif how == "jst24": ends = [w.jt(d, "24:00") for d in days]
        else: ends = [w.ny17(d) for d in days]
        _END[how] = np.searchsorted(w.t, np.array(ends, dtype="datetime64[ns]"))
    k = _END[how]
    return k[np.minimum(np.searchsorted(k, i, side="right"), len(k) - 1)]


# ---------------- statistics
def dd(d, cost):
    e = d.sort_values("x", kind="stable").pips0.values - cost
    c = np.r_[0, np.cumsum(e)]
    return float((np.maximum.accumulate(c) - c).max())


def stats(d, y, ndays, cost):
    a, b = own.YEARS[y]; z = d[d.year == y]; P = z.pips0.values - cost
    if not len(P): return dict(n=0)
    wn, l = P[P > 0], -P[P <= 0]
    mw, ml = (wn.mean() if len(wn) else 0), (l.mean() if len(l) else 0)
    f = z[z.trend_ok]
    return dict(n=len(P), per_day=round(len(P) / ndays[y], 2), win=round(100 * (P > 0).mean(), 1),
                be_win=round(100 * ml / (mw + ml), 1) if mw + ml else np.nan, pips=round(P.sum()),
                per_trade=round(P.mean(), 2), per_month=round(P.sum() / ((b - a).days / 30.44)), yardstick=1100,
                worst=round(P.min(), 1), maxdd=round(dd(z, cost)), wo_best5=round(np.sort(P)[:-5].sum()),
                trend_n=len(f), trend_pips=round((f.pips0 - cost).sum()))


def main(scratch):
    w = W(); nd = R.days(w)
    # walker check against own.Walk (no time limit) and a time-limit check
    wk = own.Walk(w.D); rng = np.random.default_rng(1)
    for _ in range(300):
        i = int(rng.integers(1000, w.N - 1000)); s = int(rng.choice([1, -1])); a, b = rng.uniform(2, 60, 2) * PIP
        px = w.S[s]["fill"][i]
        q = wk.one(pd.Timestamp(w.t[i]), s, s * (px - a), s * (px + b))
        p, k = w.walk_t(s, np.array([i]), px - a, px + b, w.N)
        assert np.isnan(q["pips"]) or abs(q["pips"] - p[0]) < 1e-6
        E = i + 30
        p2, k2 = w.walk_t(s, np.array([i]), px - a, px + b, E)
        exp = p[0] if k[0] < E else (w.S[s]["o"][E] - px) / PIP
        assert abs(p2[0] - exp) < 1e-9
    print("walker = own.Walk on 300 trades; trading days", nd, flush=True)

    ev = level_events(w)
    sets = {}
    sets["S1"] = (s1(w, False), "london"); sets["S1b"] = (s1(w, True), "london")
    for k in (1, 2):
        sets[f"S2x{k}"] = (breaks(w, "09:00", "15:00", True, lambda W_, k=k: (W_, k * W_)), "jst24")
    for t in (30, 50):
        sets[f"S3t{t}"] = (breaks(w, "09:00", "11:30", False, lambda W_, t=t: (20 * PIP, t * PIP)), "jst24")
    sets["S4"] = (s4(w), "ny17")
    sets["S7"] = (s7(w, ev, 10, 20), None); sets["S7b"] = (s7(w, ev, 5, 2), None); sets["S7r"] = (s7r(w, ev), None)
    done = {}
    for name, (d, how) in sets.items():
        d = finish(w, fixed(w, d)); d.attrs["end"] = how
        done[name] = (d, "fixed", None)
    for tf in ("M5", "M15"):
        B = bollinger(w, tf)
        for kind in ("s5", "s6"):
            done[kind.upper() + tf] = (finish(w, bb_signals(w, B, tf, kind)), kind, B)
    order = "S1 S1b S2x1 S2x2 S3t30 S3t50 S4 S5M5 S5M15 S6M5 S6M15 S7 S7b S7r".split()
    main_, rnd, qt = [], [], []
    for name in order:
        d, mode, B = done[name]
        print(name, len(d), flush=True)
        for y in (1, 2):
            for cost in COSTS:
                main_.append(dict(rule=name, year=y, side="both", cost=cost, **stats(d, y, nd, cost)))
            for s in (1, -1):
                main_.append(dict(rule=name, year=y, side="buy" if s > 0 else "sell", cost=0.5, **stats(d[d.s == s], y, nd, 0.5)))
        P = random(w, d, mode, B)
        for y in (1, 2):
            for side, s in (("both", 0), ("buy", 1), ("sell", -1)):
                m = ((d.year == y) & ((d.s == s) if s else True)).values
                if not m.any(): continue
                for cost in COSTS if not s else (0.5,):
                    tot = (P[m] - cost).sum(0); real = (d.pips0[m] - cost).sum()
                    rnd.append(dict(rule=name, year=y, side=side, cost=cost, real=round(real), rand_mean=round(tot.mean()),
                                    rand_95=round(np.quantile(tot, .95)), p=round(float((tot >= real - 1e-6).mean()), 3),
                                    rand_win=round(100 * float((P[m] - cost > 0).mean()), 1)))
        q = d.assign(q=pd.PeriodIndex(pd.DatetimeIndex(d.time) + H9, freq="Q").astype(str), p5=d.pips0 - .5)
        for k, z in q.groupby("q"):
            qt.append(dict(rule=name, quarter=k, n=len(z), pips=round(z.p5.sum())))
        d.assign(jst=pd.DatetimeIndex(d.time) + H9).to_csv((HERE / "tables" if len(d) < 3000 else Path(scratch)) / f"trades_{name}.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 50)
    for n_, t in (("main", main_), ("random", rnd), ("quarters", qt)):
        pd.DataFrame(t).to_csv(HERE / f"tables/{n_}.csv", index=False)
    a, b = pd.DataFrame(main_), pd.DataFrame(rnd)
    j = a[(a.cost == .5) & (a.side == "both")].merge(b[(b.cost == .5) & (b.side == "both")], on=["rule", "year", "side", "cost"])
    j["good"] = (j.pips > 0) & (j.pips > j.rand_mean)
    print(j.drop(columns=["side", "cost", "real", "yardstick"]).to_string(index=False))
    g = j.groupby("rule", sort=False).agg(flag=("good", "all"), worst_pt=("per_trade", "min"), nmin=("n", "min"))
    print(g.sort_values(["flag", "worst_pt"], ascending=False).to_string())
    pd.to_pickle({k: v[0] for k, v in done.items()}, Path(scratch) / "sets.pkl")


if __name__ == "__main__":
    main(sys.argv[1])
