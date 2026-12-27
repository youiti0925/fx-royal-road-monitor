"""python -B entry2.py <scratch dir>  (rules: ../PLAN.md). Data < 2024-02-01 (own.load)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "clean_v2/code"))
import numpy as np, pandas as pd
import v2, own
from own import PIP

DRAWS, EXTRA, K = 1000, 0.5, 5
NAMES = ["A1", "A4", "B1", "B2", "C", "D1", "D4", "E", "F1", "F2", "G"]


def swings(b):
    h, l = b["h"], b["l"]; n = len(h)
    H = [p for p in range(K, n - K) if h[p] > h[p-K:p].max() and h[p] >= h[p+1:p+K+1].max()]
    L = [p for p in range(K, n - K) if l[p] < l[p-K:p].min() and l[p] <= l[p+1:p+K+1].min()]
    return np.array(H), np.array(L)


class Side:
    """One side in buy form."""
    def __init__(self, W, s):
        self.W, self.s = W, s
        self.B = {tf: own.mirror(W.B[True][tf], s) for tf in ("M15", "H1", "H4", "D")}
        M = self.M = self.B["M15"]
        self.n = len(M["c"])
        self.legs = {tf: W.legs(tf, s, True) for tf in ("H1", "H4", "D")}
        self.st = {}            # direction of each frame as known at each M15 close
        for tf in ("H1", "H4", "D"):
            j = np.searchsorted(self.B[tf]["end"], M["end"], side="right") - 1
            self.st[tf] = np.where(j >= 0, self.legs[tf][0][np.clip(j, 0, None)], 0)
        self.sw = {tf: swings(self.B[tf]) for tf in ("H1", "H4", "D")}
        self.trig = np.r_[False, (M["c"][1:] > M["o"][1:]) & (M["c"][1:] > M["c"][:-1])]
        i = np.searchsorted(W.D.t, M["end"]) - 1
        self.buf = W.X.spread[np.clip(i, 0, None)] + PIP
        self.up = self.st["D"] == 1
        self.up &= self.st["H4"] == 1

    def filt(self, name):
        if name[0] == "F": return self.st["D"] == 1
        if name == "D1": return self.up & (self.st["H1"] == 1)
        return self.up

    def u_at(self, t):
        """last M15 bar closed at or before t"""
        return int(np.searchsorted(self.M["end"], t, side="right")) - 1

    def u_from(self, t):
        return int(np.searchsorted(self.M["start"], t, side="left"))

    def ext(self, t, u):
        return float(self.M["h"][self.u_from(t):u+1].max())

    def out(self, u, inval, ext, **kw):
        return dict(s=self.s, u=u, inval=float(inval), ext=float(ext), **kw)

    def wait(self, name, F, j, level, sl, t_ext, stop_t, info):
        """A / B2: from the close of frame bar j wait for a touch of level, then the M15 trigger."""
        M, B = self.M, self.B[F]; f = self.filt(name)
        u = self.u_from(B["end"][j]); k = j + 1; touched = False
        while u < self.n and M["end"][u] <= stop_t:
            while k < len(B["c"]) and B["end"][k] <= M["end"][u]:
                if B["c"][k] < sl: return None
                k += 1
            if touched and self.trig[u] and f[u] and M["c"][u] > sl - self.buf[u]:
                return self.out(u, sl, self.ext(t_ext, u), level=level, frame=F, **info)
            if not touched and M["l"][u] <= level: touched = True
            u += 1
        return None

    def breaks(self, F):
        """first frame close above the latest confirmed swing high: (j, p, level, low of the breaking leg)"""
        B = self.B[F]; H = self.sw[F][0]; out = []; done = set()
        for j in range(len(B["c"])):
            i = int(np.searchsorted(H, j - K, side="right")) - 1
            if i < 0: continue
            p = int(H[i])
            if p in done or not B["c"][j] > B["h"][p]: continue
            done.add(p)
            if (B["c"][p+1:j] > B["h"][p]).any(): continue
            out.append((j, p, float(B["h"][p]), float(B["l"][p:j+1].min())))
        return out

    def A(self, name, F):
        B = self.B[F]; ev = self.breaks(F); out = []
        for n, (j, p, lev, sl) in enumerate(ev):
            stop_t = B["end"][ev[n+1][0]] if n + 1 < len(ev) else self.M["end"][-1]
            x = self.wait(name, F, j, lev, sl, B["start"][p], stop_t, dict(t0=B["start"][p]))
            if x: out.append(x)
        return out

    def flips(self):
        st, _, _, _, E, Anc = self.legs["H1"]; B = self.B["H1"]; H = self.sw["H1"][0]; out = []
        for j in range(1, len(st)):
            if st[j] == 1 and st[j-1] == -1:
                low, top = Anc[j], Anc[j-1]
                i = int(np.searchsorted(H, min(low - 1, j - K), side="right")) - 1
                d = int(H[i])
                assert B["c"][j] > B["h"][d]
                out.append((j, d, float(B["h"][d]), float(B["l"][low]), top))
        return out

    def Bc(self):
        B, M = self.B["H1"], self.M; ev = self.flips(); o1, o2 = [], []
        for n, (j, d, lev, sl, top) in enumerate(ev):
            u = self.u_at(B["end"][j]); info = dict(t0=B["start"][top])
            if u >= 0 and self.up[u] and M["c"][u] > sl - self.buf[u]:
                o1.append(self.out(u, sl, self.ext(B["start"][top], u), level=lev, frame="H1", **info))
            stop_t = B["end"][ev[n+1][0]] if n + 1 < len(ev) else M["end"][-1]
            x = self.wait("B2", "H1", j, lev, sl, B["start"][top], stop_t, info)
            if x: o2.append(x)
        return o1, o2

    def C(self):
        B, D, M = self.B["H1"], self.B["D"], self.M
        day = np.searchsorted(D["end"], B["start"], side="right") - 1
        mday = np.searchsorted(D["end"], M["start"], side="right") - 1
        out = []; seen = set(); first = 0
        for j in range(len(B["c"])):
            d = day[j]
            if j == 0 or d != day[j-1]: first = j
            if d < 0 or d in seen or not B["c"][j] > D["h"][d]: continue
            seen.add(d)
            lev = float(D["h"][d]); sl = float(B["l"][first:j+1].min())
            stop_t = M["end"][np.flatnonzero(mday == d)[-1]]
            x = self.wait("C", "H1", j, lev, sl, B["start"][first], stop_t, dict(t0=B["start"][first], yday=D["start"][d]))
            if x: out.append(x)
        return out

    def Dl(self, name, F):
        B, M = self.B[F], self.M; L = self.sw[F][1]; f = self.filt(name); out = []
        J = np.searchsorted(B["end"], M["end"], side="right") - 1
        pair = None; last_j = -2
        for u in range(self.n):
            j = J[u]
            if j != last_j:
                for k in range(last_j + 1 if last_j >= 0 else j, j + 1):   # each newly closed frame bar
                    i = int(np.searchsorted(L, k - K, side="right")) - 1
                    new = (int(L[i-1]), int(L[i])) if i >= 1 else None
                    if new != pair:
                        pair = new; live = False; armed = touched = False
                        if pair and B["l"][pair[1]] > B["l"][pair[0]]:
                            p1, p2 = pair
                            sl_ = (B["l"][p2] - B["l"][p1]) / (p2 - p1)
                            line = lambda x, p1=p1, sl_=sl_: B["l"][p1] + (x - p1) * sl_
                            x = np.arange(p1, k + 1)
                            live = not (B["c"][p1:k+1] < line(x) - 1e-9).any()
                    elif pair and live and B["c"][k] < line(k) - 1e-9:
                        live = False
                last_j = j
            if pair is None or not live: continue
            v = float(line(j + 1))
            if touched and self.trig[u] and f[u] and M["c"][u] > v - self.buf[u]:
                p1, p2 = pair
                out.append(self.out(u, v, self.ext(B["start"][p2], u), level=v, frame=F, t0=B["start"][p1],
                                    p1=B["start"][p1], p2=B["start"][p2], y1=float(B["l"][p1]), y2=float(B["l"][p2])))
                live = False; continue
            if not armed:
                armed = M["l"][u] > v
            elif M["l"][u] <= v:
                touched = True
        return out

    def E(self):
        B, M = self.B["H1"], self.M; L = self.sw["H1"][1]; out = []; used = set()
        h, l, c = B["h"], B["l"], B["c"]
        for j in range(len(c)):
            i = int(np.searchsorted(L, j - 1 - K, side="right")) - 1
            if i < 0: continue
            p = int(L[i])
            if p in used or not l[j] < l[p]: continue
            used.add(p)
            if (l[p+1:j] < l[p]).any(): continue
            for b in range(j, min(j + 4, len(c))):
                if c[b] > l[p]:
                    u = self.u_at(B["end"][b]); sl = l[j:b+1].min()
                    if self.up[u] and M["c"][u] > sl - self.buf[u]:
                        out.append(self.out(u, sl, self.ext(B["start"][p], u), level=float(l[p]), frame="H1", t0=B["start"][p]))
                    break
        return out

    def h1_trigger(self, x):
        B = self.B["H1"]
        return x > 0 and B["c"][x] > B["o"][x] and B["c"][x] > B["c"][x-1]

    def F1(self):
        B, D = self.B["H1"], self.B["D"]; ev = self.breaks("D"); out = []
        for n, (j, p, lev, sl) in enumerate(ev):
            stop_t = D["end"][ev[n+1][0]] if n + 1 < len(ev) else B["end"][-1]
            x = int(np.searchsorted(B["start"], D["end"][j])); k = j + 1; touched = dead = False
            while x < len(B["c"]) and B["end"][x] <= stop_t and not dead:
                while k < len(D["c"]) and D["end"][k] <= B["end"][x]:
                    if D["c"][k] < sl: dead = True
                    k += 1
                if dead: break
                if touched and self.h1_trigger(x):
                    u = self.u_at(B["end"][x])
                    if self.st["D"][u] == 1 and self.M["c"][u] > sl - self.buf[u]:
                        out.append(self.out(u, sl, B["h"][int(np.searchsorted(B["start"], D["start"][p])):x+1].max(),
                                            level=lev, frame="D", t0=D["start"][p]))
                        break
                if B["l"][x] <= lev: touched = True
                x += 1
        return out

    def F2(self):
        B, D = self.B["H1"], self.B["D"]; st, _, lows, snap, E, Anc = self.legs["D"]; out = []
        J = np.searchsorted(D["end"], B["start"], side="right") - 1
        cur = None; touched = done = False; last_j = -2
        for x in range(len(B["c"])):
            j = J[x]
            if j != last_j:
                last_j = j; s0 = int(np.searchsorted(B["start"], D["end"][j])) if j >= 0 else 0; formh = -np.inf
            formh = max(formh, B["h"][x])
            if j < 0 or st[j] != 1: continue
            known = lows[:snap[j]]; e = E[j]
            if formh > D["h"][e]: q = known[-1] if known else None
            else: q = next((v for v in reversed(known) if v < e), None)
            if q is None or q < Anc[j]: continue
            a = float(D["l"][q]); z = float(max(D["h"][q:j+1].max(), formh))
            if not z > a: continue
            key = (q, z)
            if key != cur:
                cur = key; touched = False
                after = B["l"][int(np.searchsorted(B["start"], D["start"][q])) + 1:x+1]
                done = len(after) > 0 and after.min() < a
                continue
            if done: continue
            if B["l"][x] < a: done = True; continue
            if touched and self.h1_trigger(x):
                u = self.u_at(B["end"][x])
                if self.st["D"][u] == 1 and a - self.buf[u] < self.M["c"][u] < z:
                    out.append(self.out(u, a, z, level=z - 0.5 * (z - a), frame="D", t0=D["start"][q], a=a, z=z))
                    done = True; continue
            if B["l"][x] <= z - 0.5 * (z - a): touched = True
        return out


def candidates(W):
    S = {s: Side(W, s) for s in (1, -1)}
    ent = {n: [] for n in NAMES}
    for s, X in S.items():
        ent["A1"] += X.A("A1", "H1"); ent["A4"] += X.A("A4", "H4")
        b1, b2 = X.Bc(); ent["B1"] += b1; ent["B2"] += b2
        ent["C"] += X.C(); ent["D1"] += X.Dl("D1", "H1"); ent["D4"] += X.Dl("D4", "H4")
        ent["E"] += X.E(); ent["F1"] += X.F1(); ent["F2"] += X.F2()
    for r in W.entries(v2.V2).itertuples():
        ent["G"].append(dict(s=r.s, u=r.u, inval=float(r.bar["a"]), ext=float(r.bar["z"]), frame=r.htf, level=np.nan))
    frames = {}
    for n in NAMES:
        d = pd.DataFrame(ent[n])
        d["time"] = S[1].M["end"][d.u.values]
        d["year"] = 0
        for y, (a, b) in own.YEARS.items():
            d.loc[(d.time >= a) & (d.time < b), "year"] = y
        frames[n] = d[d.year > 0].drop_duplicates(["s", "u"]).sort_values(["time", "s"]).reset_index(drop=True)
    return S, frames


# ---------- walking ----------
class Table:
    """sparse table of minima: first index >= i with A <= x, and range minima."""
    def __init__(self, A):
        self.N = len(A); self.T = [A]
        k = 1
        while k < self.N:
            p = self.T[-1]; q = p.copy(); q[:-k] = np.minimum(p[:-k], p[k:]); self.T.append(q); k *= 2

    def first_le(self, i, x):
        pos = i.copy()
        for k in range(len(self.T) - 1, -1, -1):
            step = 1 << k
            m = (pos + step <= self.N) & (self.T[k][np.minimum(pos, self.N - 1)] > x)
            pos += m * step
        return pos

    def rmin(self, i, e):
        k = np.log2(e - i).astype(int)
        T = self.T
        out = np.empty(len(i))
        for v in np.unique(k):
            m = k == v
            out[m] = np.minimum(T[v][i[m]], T[v][e[m] - (1 << v)])
        return out


class Walker:
    def __init__(self, W):
        self.t = W.D.t; self.N = len(self.t)
        self.S = {}
        for s in (1, -1):
            X = W.X.SIDE[s]
            self.S[s] = dict(fill=X["fill"], o=X["o"], c=X["c"], lo=Table(X["l"]), hi=Table(-X["h"]))

    def minute(self, when):
        return np.searchsorted(self.t, when + np.timedelta64(1, "m"))

    def walk(self, s, i, stop, target):
        """pips (after +0.5) and exit minute; stop first in a shared minute."""
        X = self.S[s]; N = self.N
        ks = X["lo"].first_le(i, stop + 1e-9); kt = X["hi"].first_le(i, -(target - 1e-9))
        k = np.minimum(ks, kt); kk = np.minimum(k, N - 1); o = X["o"][kk]
        ex = np.where(k >= N, X["c"][N-1],
                      np.where(ks <= kt, np.minimum(o, stop), np.where(k == i, np.maximum(o, target), target)))
        return (ex - X["fill"][i]) / PIP - EXTRA, kk

    def excursion(self, s, i, hours):
        X = self.S[s]
        e = np.searchsorted(self.t, self.t[i] + np.timedelta64(hours, "h"))
        e = np.maximum(e, i + 1)
        f = X["fill"][i]
        return (-X["hi"].rmin(i, e) - f) / PIP, (f - X["lo"].rmin(i, e)) / PIP


def evaluate(W, S, Wk, name, d, rng):
    n = len(d); M = S[1].M
    i = Wk.minute(d.time.values.astype("datetime64[ns]"))
    d = d[i < Wk.N].reset_index(drop=True); i = i[i < Wk.N]; n = len(d)
    fill = np.array([Wk.S[s]["fill"][k] for s, k in zip(d.s, i)])
    stop = np.array([r.inval - S[r.s].buf[r.u] for r in d.itertuples()])
    dist = fill - stop                      # own distance
    tdist = d.ext.values - fill
    can = (dist > 0) & (tdist > 0)          # chart exit possible
    R_i = np.zeros((n, DRAWS), int)
    for r in d.itertuples():
        X = S[r.s]
        a, b = own.YEARS[r.year]
        f = X.filt(name)
        if name == "G": f = f & (X.st[r.frame] == 1)
        pool = np.flatnonzero(f & (M["end"] >= np.datetime64(a)) & (M["end"] < np.datetime64(b)))
        pool = pool[Wk.minute(M["end"][pool]) < Wk.N]
        R_i[r.Index] = Wk.minute(M["end"][rng.choice(pool, DRAWS)])
    res = {}                                 # reading -> (real n, rand n x DRAWS)
    exit_k = np.zeros(n, int)
    for rd in ("own", "20", "40", "chart", "4h_b", "4h_w", "24h_b", "24h_w", "72h_b", "72h_w"):
        real = np.full(n, np.nan); rand = np.full((n, DRAWS), np.nan)
        for s in (1, -1):
            m = (d.s == s).values
            if not m.any(): continue
            idx = np.flatnonzero(m)
            ii = i[idx]; ri = R_i[idx].ravel()
            fl, rf = Wk.S[s]["fill"][ii], Wk.S[s]["fill"][ri]
            rep = lambda a: np.repeat(a, DRAWS)
            if rd.endswith(("_b", "_w")):
                h = int(rd.split("h")[0]); w = 0 if rd.endswith("_b") else 1
                real[idx] = Wk.excursion(s, ii, h)[w]
                rand[idx] = Wk.excursion(s, ri, h)[w].reshape(-1, DRAWS)
                continue
            if rd == "chart":
                sd, td = dist[idx], tdist[idx]
            else:
                sd = td = dist[idx] if rd == "own" else np.full(len(idx), int(rd) * PIP)
            ok = (sd > 0) & (td > 0)
            p, k = Wk.walk(s, ii, fl - sd, fl + td)
            real[idx] = np.where(ok, p, np.nan)
            if rd == "chart": exit_k[idx] = k
            p, _ = Wk.walk(s, ri, rf - rep(sd), rf + rep(td))
            rand[idx] = np.where(ok[:, None], p.reshape(-1, DRAWS), np.nan)
        res[rd] = (real, rand)
    d = d.assign(i=i, fill=d.s * fill, stop=d.s * stop, target=d.s * d.ext, stop_pips=dist / PIP, target_pips=tdist / PIP,
                 pips_own=res["own"][0], pips20=res["20"][0], pips40=res["40"][0], pips=res["chart"][0], k=exit_k)
    d["hold_days"] = np.where(d.pips.notna(), (Wk.t[exit_k] - Wk.t[i]) / np.timedelta64(1, "D"), np.nan)
    d["R"] = d.pips / d.stop_pips
    return d, res


def maxdd(p):
    c = np.r_[0, np.cumsum(p)]
    return float((np.maximum.accumulate(c) - c).max())


def main():
    W = v2.World()
    S, frames = candidates(W)
    Wk = Walker(W)
    # check the vector walker against run.Ctx.walk (the strict walker)
    rng = np.random.default_rng(1)
    for s in (1, -1):
        ii = rng.integers(0, Wk.N - 1, 300); f = Wk.S[s]["fill"][ii]
        st_, tg = f - rng.uniform(.02, 1.0, 300), f + rng.uniform(.02, 1.0, 300)
        p, _ = Wk.walk(s, ii, st_, tg)
        ref = [(W.X.walk(s, int(a), b, W.X.N, c)[0] - d) / PIP - EXTRA for a, b, c, d in zip(ii, st_, tg, f)]
        assert np.allclose(p, ref), "walker"
    print("walker equals run.Ctx.walk on 600 random trades", flush=True)

    rng = np.random.default_rng(3)
    weeks = {y: (b - a).days / 7 for y, (a, b) in own.YEARS.items()}
    g = frames["G"]
    main_r, side_r, exc_r, flag_r = [], [], [], []
    for name in NAMES:
        d, res = evaluate(W, S, Wk, name, frames[name], rng)
        frames[name] = d
        near = np.array([((g.s == r.s) & ((g.time - r.time).abs() <= pd.Timedelta("4h"))).any() for r in d.itertuples()])
        d["near_G"] = near
        chance = np.ones(DRAWS, bool); beat = []; strict = []; pos = []; edge = []
        for y in (1, 2):
            m = (d.year == y).values
            row = dict(cand=name, year=y, n=int(m.sum()), per_week=round(m.sum() / weeks[y], 2),
                       near_v2_pct=round(100 * near[m].mean()), stop_med=round(float(d.stop_pips[m].median()), 1),
                       target_med=round(float(d.target_pips[m].median()), 1))
            for rd, col in (("own", "pips_own"), ("20", "pips20"), ("40", "pips40")):
                real = res[rd][0][m]; real = real[~np.isnan(real)]
                rand = res[rd][1][m]; rand = rand[~np.isnan(rand[:, 0])]
                w = 100 * (real > 0).mean(); rw = 100 * (rand > 0).mean(0)
                row.update({f"win_{rd}": round(w, 1), f"rand_{rd}": round(rw.mean(), 1), f"p95_{rd}": round(float(np.quantile(rw, .95)), 1),
                            f"p_{rd}": round(float((rw >= w - 1e-9).mean()), 3), f"pips_sym{rd}": round(real.sum())})
                if rd == "own":
                    beat.append(w > rw.mean()); strict.append(row["p_own"] <= .05); edge.append(w - rw.mean())
                    chance &= rw > rw.mean()
            t = d[m & d.pips.notna().values].sort_values("k")
            p = t.pips.values
            rand = res["chart"][1][m]; rand = rand[~np.isnan(rand[:, 0])]
            tot = rand.sum(0)
            row.update(ch_n=len(t), ch_win=round(100 * (p > 0).mean(), 1), ch_pips=round(p.sum()), ch_per=round(p.mean(), 1),
                       ch_worst=round(p.min()), ch_maxdd=round(maxdd(p)), ch_R=round(float(t.R.sum()), 1),
                       ch_wo5=round(np.sort(p)[:-5].sum()), hold_med_d=round(float(t.hold_days.median()), 2),
                       hold_mean_d=round(float(t.hold_days.mean()), 1),
                       ch_rand=round(tot.mean()), ch_rand_p95=round(float(np.quantile(tot, .95))),
                       ch_p=round(float((tot >= p.sum() - 1e-9).mean()), 3))
            pos.append(p.sum() > 0); chance &= tot > 0
            main_r.append(row)
            e = dict(cand=name, year=y)
            for h in (4, 24, 72):
                for w_, lab in (("b", "best"), ("w", "worst")):
                    real, rand = res[f"{h}h_{w_}"]
                    e[f"{lab}{h}"] = round(float(np.median(real[m])), 1)
                    e[f"{lab}{h}_rand"] = round(float(np.median(rand[m], axis=0).mean()), 1)
            exc_r.append(e)
            for s in (1, -1):
                mm = m & (d.s == s).values
                if not mm.any(): continue
                x = d[mm]; q = x[x.pips.notna()]
                rw = res["own"][1][mm]; rw = rw[~np.isnan(rw[:, 0])]
                rc = res["chart"][1][mm]; rc = rc[~np.isnan(rc[:, 0])]
                side_r.append(dict(cand=name, year=y, side="long" if s > 0 else "short", n=len(x),
                                   per_week=round(len(x) / weeks[y], 2), near_v2_pct=round(100 * x.near_G.mean()),
                                   win_own=round(100 * (x.pips_own.dropna() > 0).mean(), 1), rand_own=round(100 * (rw > 0).mean(), 1),
                                   pips20=round(x.pips20.sum()), pips40=round(x.pips40.sum()),
                                   ch_pips=round(q.pips.sum()), ch_per=round(q.pips.mean(), 1), ch_rand=round(rc.sum(0).mean())))
        flag_r.append(dict(cand=name, above_random_both=all(beat), pips_pos_both=all(pos), flag=all(beat) and all(pos),
                           strict=all(beat) and all(pos) and all(strict), chance_p=round(float(chance.mean()), 3),
                           min_edge=round(min(edge), 1)))
        print(name, len(d), flush=True)
    T = HERE / "tables"
    for fn, rows in (("main", main_r), ("sides", side_r), ("excursion", exc_r), ("flags", flag_r)):
        pd.DataFrame(rows).to_csv(T / f"{fn}.csv", index=False)
    pd.concat([frames[n].assign(cand=n) for n in NAMES])[
        ["cand", "year", "time", "s", "u", "frame", "level", "inval", "ext", "fill", "stop", "target", "stop_pips",
         "target_pips", "pips_own", "pips20", "pips40", "pips", "R", "hold_days", "near_G"]].round(3).to_csv(T / "trades.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60)
    for rows in (main_r, exc_r, flag_r):
        print(pd.DataFrame(rows).set_index(["cand"] + (["year"] if "year" in rows[0] else [])).to_string())
    print(pd.DataFrame(side_r).to_string(index=False))
    pd.to_pickle(frames, Path(sys.argv[1]) / "frames.pkl")


if __name__ == "__main__":
    main()
