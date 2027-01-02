"""python -B rules.py <scratch dir>   (rules: ../PLAN.md). Experiment. Data < 2024-02-01 (own.load)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
for p in ("zone_year2/check", "exit_chart/code", "clean_v2/code"):
    sys.path.insert(0, str(HERE.parent / p))
import numpy as np, pandas as pd
import own, v2
from own import PIP

COSTS, DRAWS, MIN = (0.0, 0.5, 1.0), 1000, np.timedelta64(1, "m")


class Table:
    """sparse table: first index >= i where a[k] <= v (a = lows) ."""
    def __init__(self, a):
        self.N = len(a); self.T = [a]
        j = 1
        while (1 << j) <= self.N:
            p, h = self.T[-1], 1 << (j - 1)
            self.T.append(np.minimum(p[:-h], p[h:])); j += 1

    def first_le(self, i, v):
        pos = np.array(i, np.int64).copy(); v = np.broadcast_to(v, pos.shape) + 1e-9
        for j in range(len(self.T) - 1, -1, -1):
            T = self.T[j]; inside = pos < len(T)
            go = inside & (T[np.minimum(pos, len(T) - 1)] > v)
            pos[go] += 1 << j
        return np.minimum(pos, self.N)


class M:
    def __init__(self):
        self.W = v2.World(); D = self.W.D; self.D = D
        self.t = D.t; self.N = N = len(D.t)
        assert D.m.t.max() < pd.Timestamp("2024-02-01")
        wk = own.Walk(D); end = D.t + MIN
        jst = pd.DatetimeIndex(D.t) + pd.Timedelta("9h")
        self.hour = jst.hour.values; self.hm = jst.hour.values * 60 + jst.minute.values
        self.year = np.zeros(N, int)
        for y, (a, b) in own.YEARS.items():
            self.year[(D.t >= np.datetime64(a)) & (D.t < np.datetime64(b))] = y
        B = self.W.B[True]
        self.state = {}
        for tf in ("D", "H1"):
            st = own.direction(B[tf])[0]
            j = np.searchsorted(B[tf]["end"], end, side="right") - 1
            self.state[tf] = np.where(j >= 0, st[np.clip(j, 0, None)], 0)
        self.S = {}
        for s in (1, -1):
            inn, out = (wk.ask, wk.bid) if s > 0 else (wk.bid, wk.ask)
            o, h, l, c = out
            x = dict(fill=s * inn[0], o=s * o, h=s * (h if s > 0 else l), l=s * (l if s > 0 else h), c=s * c,
                     spread=np.maximum(wk.ask[3] - wk.bid[3], 0.4 * PIP))
            bo, bh, bl, bc = wk.bid
            x.update(bo=s * bo, bh=s * (bh if s > 0 else bl), bl=s * (bl if s > 0 else bh), bc=s * bc)
            x["ema"] = pd.Series(x["bc"]).ewm(span=20, adjust=False).mean().values
            x["low"] = Table(x["l"]); x["high"] = Table(-x["h"])
            above = x["bc"] > x["ema"]   # buy form: close beyond EMA against a short = handled by mirroring
            x["below_next"] = np.where(x["bc"] < x["ema"], np.arange(N), N)
            x["below_next"] = np.minimum.accumulate(x["below_next"][::-1])[::-1]
            self.S[s] = x

    # ---- exits, buy form
    def walk(self, s, i, stop, tg):
        X = self.S[s]; N = self.N
        i = np.asarray(i, np.int64); stop = np.broadcast_to(stop, i.shape); tg = np.broadcast_to(tg, i.shape)
        ks = X["low"].first_le(i, stop); kt = X["high"].first_le(i, -tg)
        hs = (ks <= kt) & (ks < N); ht = (~hs) & (kt < N)
        ex = np.full(i.shape, X["c"][N - 1]); k = np.full(i.shape, N - 1)
        ex[hs] = np.minimum(X["o"][ks[hs]], stop[hs]); k[hs] = ks[hs]
        ex[ht] = np.where(kt[ht] == i[ht], np.maximum(X["o"][kt[ht]], tg[ht]), tg[ht]); k[ht] = kt[ht]
        return (ex - X["fill"][i]) / PIP, k

    def walk_ema(self, s, i, tg):
        """T3 (buy form): stop = first 1m close below the EMA, out at the next open; target limit."""
        X = self.S[s]; N = self.N
        i = np.asarray(i, np.int64); tg = np.broadcast_to(tg, i.shape)
        kc = X["below_next"][i]; kt = X["high"].first_le(i, -tg)
        ht = (kt <= kc) & (kt < N); hc = (~ht) & (kc + 1 < N)
        ex = np.full(i.shape, X["c"][N - 1]); k = np.full(i.shape, N - 1)
        ex[hc] = X["o"][kc[hc] + 1]; k[hc] = kc[hc] + 1
        ex[ht] = np.where(kt[ht] == i[ht], np.maximum(X["o"][kt[ht]], tg[ht]), tg[ht]); k[ht] = kt[ht]
        return (ex - X["fill"][i]) / PIP, k


def frame(M_, tf, s):
    b = own.mirror(M_.W.B[True][tf], s)
    return b


def t1(W, tf, kind):
    rows = []; skipped = 0; end = W.t + MIN
    for s in (1, -1):
        b = frame(W, tf, s); X = W.S[s]
        c = pd.Series(b["c"])
        ma = (c.rolling(200).mean() if kind == "sma" else c.ewm(span=200, adjust=False, min_periods=200).mean()).values
        piv = [p for p in range(5, len(c) - 5) if b["l"][p] < b["l"][p-5:p].min() and b["l"][p] <= b["l"][p+1:p+6].min()]
        piv = np.array(piv)
        jj = np.searchsorted(b["end"], end, side="right") - 1
        lo = np.searchsorted(W.t, b["start"]); hi = np.searchsorted(W.t, b["end"])
        bl = X["bl"]; run = 0; runhi = -np.inf
        for k in range(len(c)):           # frame bar k is forming; line = ma[k-1]
            a, z = lo[k], hi[k]
            line = ma[k-1] if k else np.nan
            touched = False
            if not np.isnan(line) and z > a:
                hit = np.flatnonzero(bl[a:z] <= line)
                if len(hit):
                    touched = True; u = a + int(hit[0])
                    if run >= 20 and W.year[u] and W.state["D"][u] == s:
                        price = X["bc"][u]
                        known = piv[piv + 5 <= k - 1]
                        q = next((p for p in known[::-1] if b["l"][p] < price), None)
                        tg = max(runhi, X["bh"][a:u+1].max())
                        i = int(np.searchsorted(W.t, end[u] + MIN))
                        if q is None or i >= W.N:
                            skipped += 1
                        else:
                            stop = b["l"][q] - (X["spread"][u] + PIP)
                            if stop < X["fill"][i] < tg:
                                rows.append(dict(s=s, sig=u, i=i, stop=stop, tg=tg, line=line, q=int(q), k=k, run=run))
                            else:
                                skipped += 1
            # close bar k
            if not np.isnan(ma[k]) and not touched and b["l"][k] > ma[k]:
                run += 1; runhi = max(runhi, b["h"][k])
            else:
                run = 0; runhi = -np.inf
    return pd.DataFrame(rows).sort_values("i").reset_index(drop=True), skipped


def one_at_a_time(W, cand, walker):
    """cand sorted by fill index; walker(row) -> (pips, exit index)."""
    res, free = [], {}
    cand = cand.sort_values("i", kind="stable")
    pips, k = walker(cand)
    out, busy = [], -1
    for n, i in enumerate(cand.i.values):
        if i > busy:
            out.append(n); busy = k[n]
    d = cand.iloc[out].copy(); d["pips0"] = pips[out]; d["x"] = k[out]
    return d.reset_index(drop=True)


def t2(W):
    rows = []
    pct = np.array([0.001, 0.002, 0.003, 0.004]); dist = np.array([2, 3, 4, 4])
    for s in (1, -1):
        X = W.S[s]
        e = np.r_[np.nan, X["ema"][:-1]]
        line = e[:, None] - np.abs(e)[:, None] * pct[None, :]
        deep = ((X["bl"][:, None] < line) & (X["bc"][:, None] > line))  # pierced and closed back
        pierced = (X["bl"][:, None] < line).sum(1)
        zone = pierced - 1
        ok = (zone >= 0) & deep[np.arange(W.N), np.clip(zone, 0, None)]
        touch = X["bh"] >= e
        used = -1
        for u in np.flatnonzero((zone >= 0) | touch):
            if touch[u]: used = -1
            if ok[u] and zone[u] > used and u > 200 and u + 1 < W.N and W.year[u + 1]:
                rows.append(dict(s=s, sig=u, i=u + 1, zone=int(zone[u]), d=int(dist[zone[u]])))
                used = zone[u]
    c = pd.DataFrame(rows)
    def walker(c):
        p = np.zeros(len(c)); k = np.zeros(len(c), int)
        for s in (1, -1):
            m = c.s.values == s; i = c.i.values[m]; px = W.S[s]["fill"][i]; d = c.d.values[m] * PIP
            p[m], k[m] = W.walk(s, i, px - d, px + d)
        return p, k
    d = one_at_a_time(W, c, walker)
    px = np.array([W.S[r.s]["fill"][r.i] for r in d.itertuples()])
    d["stop"] = px - d.d * PIP; d["tg"] = px + d.d * PIP
    return d


def t3(W):
    rows = []
    for s in (1, -1):           # buy form: pullback DOWN to the EMA in an H1 up state
        X = W.S[s]
        e = np.r_[np.nan, X["ema"][:-1]]
        above = pd.Series(X["bc"] > X["ema"]).rolling(5).sum().shift(1).values == 5
        fresh = np.r_[False, X["bl"][:-1] > X["ema"][:-1]]
        sig = above & fresh & (X["bl"] <= e) & (X["bc"] > e) & (W.state["H1"] == s)
        for u in np.flatnonzero(sig):
            if u + 1 < W.N and W.year[u + 1]:
                rows.append(dict(s=s, sig=int(u), i=int(u) + 1))
    c = pd.DataFrame(rows)
    def walker(c):
        p = np.zeros(len(c)); k = np.zeros(len(c), int)
        for s in (1, -1):
            m = c.s.values == s; i = c.i.values[m]
            p[m], k[m] = W.walk_ema(s, i, W.S[s]["fill"][i] + 10 * PIP)
        return p, k
    return one_at_a_time(W, c, walker)


def t4(W, X_, hours):
    rows = []
    H = W.W.B[True]["H1"]
    for s in (1, -1):
        b = own.mirror(H, s); X = W.S[s]; l = b["l"]
        bl, bh, bc = X["bl"], X["bh"], X["bc"]
        low = Table(bl)
        for p in range(5, len(l) - 5):
            if not (l[p] < l[p-5:p].min() and l[p] <= l[p+1:p+6].min()): continue
            L = l[p]
            a = int(np.searchsorted(W.t, b["end"][p+5]))
            if a >= W.N: continue
            pos = np.array([a])
            T = low.T
            for j in range(len(T) - 1, -1, -1):     # first 1m low strictly below L
                if pos[0] < len(T[j]) and T[j][pos[0]] >= L: pos[0] += 1 << j
            c0 = int(pos[0])
            if c0 >= W.N or c0 < a: continue
            for u in range(c0, min(c0 + 5, W.N - 1)):
                w0 = u - 4
                if w0 < 1 or not (bc[w0 - 1] > L) or bc[u] <= L: continue
                m = w0 + int(np.argmin(bl[w0:u+1])); origin = bh[w0:m+1].max()
                if (origin - bl[m]) / PIP < X_ - 1e-9: continue
                i = u + 1
                if not W.year[i]: break
                if hours and not (540 <= W.hm[i] < 660 or 960 <= W.hm[i] < 1140 or W.hm[i] >= 1350 or W.hm[i] < 60): break
                px = X["fill"][i]
                if origin > px:
                    rows.append(dict(s=s, sig=u, i=i, stop=px - 20 * PIP, tg=origin, level=L, p=p, origin=origin, m=m))
                break
    c = pd.DataFrame(rows)
    def walker(c):
        pp = np.zeros(len(c)); k = np.zeros(len(c), int)
        for s in (1, -1):
            m = c.s.values == s
            pp[m], k[m] = W.walk(s, c.i.values[m], c.stop.values[m], c.tg.values[m])
        return pp, k
    return one_at_a_time(W, c, walker)


# ---- evaluation
def days(W):
    B = W.W.B[True]["D"]
    return {y: int(((B["start"] >= np.datetime64(a)) & (B["start"] < np.datetime64(b))).sum()) for y, (a, b) in own.YEARS.items()}


def finish(W, d, mode):
    if mode == "t1":
        for s in (1, -1):
            m = d.s == s
            p, k = W.walk(s, d.i[m].values, d.stop[m].values, d.tg[m].values)
            d.loc[m, "pips0"] = p; d.loc[m, "x"] = k
        d["x"] = d.x.astype(int)
    d["year"] = W.year[d.i.values]
    d["px"] = [W.S[r.s]["fill"][r.i] for r in d.itertuples()]
    d["time"] = W.t[d.i.values]; d["exit_time"] = W.t[d.x.values]
    return d


def stats(d, y, ndays, cost):
    a, b = own.YEARS[y]; z = d[d.year == y]; P = z.pips0.values - cost
    if not len(P): return dict(n=0)
    e = z.sort_values("x", kind="stable").pips0.values - cost; c = np.r_[0, np.cumsum(e)]
    w, l = P[P > 0], -P[P <= 0]
    mw, ml = (w.mean() if len(w) else 0), (l.mean() if len(l) else 0)
    return dict(n=len(P), per_day=round(len(P) / ndays[y], 2), per_week=round(len(P) / ((b - a).days / 7), 2),
                win=round(100 * (P > 0).mean(), 1), be_win=round(100 * ml / (mw + ml), 1) if mw + ml else np.nan,
                pips=round(P.sum()), per_trade=round(P.mean(), 2), per_month=round(P.sum() / ((b - a).days / 30.44)),
                worst=round(P.min(), 1), maxdd=round(float((np.maximum.accumulate(c) - c).max())))


def pools(W, d, mode):
    """random fill minutes for every entry, shape (n, DRAWS)."""
    rng = np.random.default_rng(3)
    out = np.zeros((len(d), DRAWS), np.int64); cache = {}
    st = W.state["H1" if mode == "t3" else "D"]
    prev = np.r_[0, st[:-1]]
    for n, r in enumerate(d.itertuples()):
        key = (r.year, int(W.hour[r.i]), int(st[r.sig]), r.s if mode == "t3" else 0)
        if key not in cache:
            m = (W.year == key[0]) & (W.hour == key[1]) & (prev == key[2])
            if mode == "t3":
                X = W.S[r.s]
                m &= np.r_[False, X["bc"][:-1] > X["ema"][:-1]]
            cache[key] = np.flatnonzero(m)
        out[n] = cache[key][rng.integers(len(cache[key]), size=DRAWS)]
    return out


def random(W, d, mode, sym=False):
    """pips (cost 0) of shape (n, DRAWS), and the random minutes."""
    R = pools(W, d, mode); P = np.zeros(R.shape)
    for s in (1, -1):
        m = (d.s == s).values
        if not m.any(): continue
        i = R[m].ravel(); px = W.S[s]["fill"][i]
        if mode == "t3":
            p, _ = W.walk_ema(s, i, px + 10 * PIP)
        else:
            sd = (d.px - d.stop).values[m].repeat(DRAWS)
            td = sd if sym else (d.tg - d.px).values[m].repeat(DRAWS)
            p, _ = W.walk(s, i, px - sd, px + td)
        P[m] = p.reshape(-1, DRAWS)
    return P, R


def excursion(W, s, i, hours):
    """best / worst move in pips within the next hours of clock time."""
    s = np.asarray(s); i = np.asarray(i)
    best, worst = np.zeros(len(i)), np.zeros(len(i))
    j = np.searchsorted(W.t, W.t[i] + np.timedelta64(hours, "h"))
    for side in (1, -1):
        X = W.S[side]
        for n in np.flatnonzero(s == side):
            a, b = i[n], max(j[n], i[n] + 1); px = X["fill"][a]
            best[n] = (X["h"][a:b].max() - px) / PIP; worst[n] = (px - X["l"][a:b].min()) / PIP
    return best, worst


def main(scratch):
    W = M(); nd = days(W)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 50)
    # walker check against own.Walk
    wk = own.Walk(W.D); rng = np.random.default_rng(1)
    for _ in range(300):
        i = int(rng.integers(1000, W.N - 1000)); s = int(rng.choice([1, -1])); a, b = rng.uniform(2, 60, 2) * PIP
        px = W.S[s]["fill"][i]
        q = wk.one(pd.Timestamp(W.t[i]), s, s * (px - a), s * (px + b))
        p = W.walk(s, np.array([i]), px - a, px + b)[0][0]
        assert np.isnan(q["pips"]) or abs(q["pips"] - p) < 1e-6, (i, s, q, p)
    print("walker = own.Walk on 300 trades; trading days", nd)
    sets, skips = {}, {}
    for name, tf, kind in (("T1a", "H1", "sma"), ("T1b", "H4", "sma"), ("T1c", "H1", "ema")):
        d, sk = t1(W, tf, kind); sets[name] = (finish(W, d, "t1"), "t1"); skips[name] = sk
    print("T1 skipped (no stop place / fill beyond stop or target)", skips)
    sets["T2"] = (finish(W, t2(W), "t2"), "t2")
    sets["T3"] = (finish(W, t3(W), "t3"), "t3")
    for X_ in (15, 25):
        sets[f"T4x{X_}"] = (finish(W, t4(W, X_, True), "t4"), "t4")
        sets[f"T4x{X_}all"] = (finish(W, t4(W, X_, False), "t4"), "t4")
    main_, rnd, sym, exc = [], [], [], []
    for name, (d, mode) in sets.items():
        print(name, len(d), flush=True)
        if not len(d): continue
        d.to_csv(HERE / f"tables/trades_{name}.csv", index=False) if len(d) < 3000 else d.to_csv(Path(scratch) / f"trades_{name}.csv", index=False)
        for y in (1, 2):
            for cost in COSTS:
                main_.append(dict(rule=name, year=y, cost=cost, **stats(d, y, nd, cost)))
        P, R = random(W, d, mode)
        for y in (1, 2):
            m = (d.year == y).values
            if not m.any(): continue
            for cost in COSTS:
                tot = (P[m] - cost).sum(0); real = (d.pips0[m] - cost).sum()
                rnd.append(dict(rule=name, year=y, cost=cost, real=round(real), rand_mean=round(tot.mean()),
                                rand_95=round(np.quantile(tot, .95)), p=round(float((tot >= real - 1e-6).mean()), 3),
                                rand_win=round(100 * float((P[m] - cost > 0).mean()), 1)))
        if mode in ("t1", "t4"):
            sd = (d.px - d.stop).values
            p = np.zeros(len(d))
            for s in (1, -1):
                m = (d.s == s).values
                p[m] = W.walk(s, d.i.values[m], d.px.values[m] - sd[m], d.px.values[m] + sd[m])[0]
            Ps, _ = random(W, d, mode, sym=True)
            for y in (1, 2):
                m = (d.year == y).values
                if not m.any(): continue
                rw = 100 * (Ps[m] - .5 > 0).mean(0); w = 100 * (p[m] - .5 > 0).mean()
                sym.append(dict(rule=name, year=y, n=int(m.sum()), stop_med=round(float(np.median(sd[m])) / PIP, 1),
                                target_med=round(float(np.median((d.tg - d.px)[m])) / PIP, 1), win=round(w, 1),
                                rand_win=round(float(rw.mean()), 1), p=round(float((rw >= w - 1e-9).mean()), 3),
                                pips=round(float((p[m] - .5).sum()))))
            for h in (4, 24):
                b, w_ = excursion(W, d.s.values, d.i.values, h)
                rb, rw_ = excursion(W, d.s.values.repeat(200), R[:, :200].ravel(), h)
                for y in (1, 2):
                    m = (d.year == y).values
                    if not m.any(): continue
                    mr = m.repeat(200)
                    exc.append(dict(rule=name, year=y, hours=h, best=round(float(np.median(b[m]))), worst=round(float(np.median(w_[m]))),
                                    rand_best=round(float(np.median(rb[mr]))), rand_worst=round(float(np.median(rw_[mr])))))
    for n, t in (("main", main_), ("random", rnd), ("symmetric", sym), ("excursion", exc)):
        t = pd.DataFrame(t); t.to_csv(HERE / f"tables/{n}.csv", index=False); print(f"== {n}"); print(t.to_string(index=False))
    z = sets["T2"][0].copy(); z["p"] = z.pips0 - .5
    zz = z.groupby(["year", "zone"]).agg(n=("p", "size"), win=("p", lambda x: round(100 * (x > 0).mean(), 1)),
                                         win0=("pips0", lambda x: round(100 * (x > 0).mean(), 1)), pips=("p", "sum"), pips0=("pips0", "sum"))
    print(zz); zz.to_csv(HERE / "tables/t2_zones.csv")

    # T5
    X = W.W.X
    E = W.W.entries(v2.V2); rows = []
    for r in E.itertuples():
        v, b = r.vis, r.bar; s = v["s"]; base = W.W.exits(v, b, True)
        p = X.places(v, b); i = X.minute(p["sig"]); px = X.SIDE[s]["fill"][i]; z, q2, hard = b["z"], p["q2"], p["hard"]["P2"]
        lvl = (np.floor(px / 0.5 + 1e-9) + 1) * 0.5
        if lvl - 2 * PIP <= px + 1e-9: lvl += 0.5
        tp = lvl - 2 * PIP
        for e, tg in (("X1", [q2, z] if q2 < z else [z]), ("X2", [z])):
            if e not in base: continue
            res = [X.walk(s, i, hard, X.N, min(t, tp)) for t in tg]
            new = float(np.mean([(a[0] - px) / PIP for a in res])) - .5
            rows.append(dict(exit=e, year=r.year, changed=any(tp < t - 1e-9 for t in tg), old=base[e]["pips"], new=new))
    T = pd.DataFrame(rows); T["diff"] = T.new - T.old
    g = T.groupby(["exit", "year"]).agg(n=("old", "size"), changed=("changed", "sum"), old=("old", "sum"), new=("new", "sum"), diff=("diff", "sum"),
                                        win_old=("old", lambda x: round(100 * (x > 0).mean(), 1)), win_new=("new", lambda x: round(100 * (x > 0).mean(), 1))).round(0)
    print("== T5"); print(g.to_string()); g.to_csv(HERE / "tables/t5.csv")
    pd.to_pickle({k: v[0] for k, v in sets.items()}, Path(scratch) / "sets.pkl")


if __name__ == "__main__":
    main(sys.argv[1])
