"""python -B v2.py  (rules: ../PLAN.md). Data < 2024-02-01 (own.load)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
sys.path.insert(0, str(HERE.parent / "exit_chart/code"))
import numpy as np, pandas as pd
import own, run
from own import PIP

STEPS = ("lines", "onestart", "memory", "beyond", "allbars", "retry", "fill", "h4tie", "daily", "atr", "nofilter")
OLD, V2 = frozenset(), frozenset(STEPS)
EXITS, DRAWS, EXTRA = ("X0", "X1", "X2"), 1000, 0.5


def legs(b, k=5):
    """own.direction() loop again, also returning per bar the running extreme and the extreme bar of the previous leg."""
    h, l, c = b["h"], b["l"], b["c"]
    st, flip, lows, snap = own.direction(b)
    highs, s, ext, anc, E, A = [], 0, 0, 0, [], []
    for i in range(len(c)):
        p = i - k
        if p >= k and h[p] > h[p-k:p].max() and h[p] >= h[p+1:i+1].max(): highs.append(p)
        lo = lows[:snap[i]]
        if s == 0:
            if highs and c[i] > h[highs[-1]]: s, ext = 1, i
            elif lo and c[i] < l[lo[-1]]: s, ext = -1, i
        elif s == 1:
            if h[i] > h[ext]: ext = i
            d = next((q for q in reversed(lo) if q < ext), None)
            if d is not None and c[i] < l[d]: s, anc, ext = -1, ext, ext + int(np.argmin(l[ext:i+1]))
        else:
            if l[i] < l[ext]: ext = i
            d = next((q for q in reversed(highs) if q < ext), None)
            if d is not None and c[i] > h[d]: s, anc, ext = 1, ext, ext + int(np.argmax(h[ext:i+1]))
        assert s == st[i]
        E.append(ext); A.append(anc)
    return st, flip, lows, snap, E, A


class World:
    def __init__(self):
        self.X = run.Ctx()
        self.D = self.X.D
        M = self.D.B["M15"]
        self.B = {False: self.D.B}
        P = dict(self.D.B)
        for tf in ("H4", "D"):
            b = self.D.B[tf]
            ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
            keep = ~((ny.dayofweek == 4) & (ny.hour >= 17))
            P[tf] = {k: v[np.asarray(keep)] for k, v in b.items()}
            print("dropped Friday-17:00 bars", tf, int((~keep).sum()))
        self.B[True] = P
        # standard Wilder ATR for M15
        pc = np.r_[M["c"][0], M["c"][:-1]]
        tr = np.maximum(M["h"], pc) - np.minimum(M["l"], pc)
        a = np.full(len(tr), np.nan); v = tr[:14].mean(); a[13] = v
        for i in range(14, len(tr)):
            v += (tr[i] - v) / 14; a[i] = v
        self.atr = a
        self.cache_legs, self.cache_det, self.cache_exit = {}, {}, {}

    def legs(self, tf, s, daily):
        key = (tf, s, daily and tf in ("H4", "D"))
        if key not in self.cache_legs:
            self.cache_legs[key] = legs(own.mirror(self.B[key[2]][tf], s))
        return self.cache_legs[key]

    def detect(self, htf, s, f):
        key = (htf, s) + tuple(x in f for x in ("lines", "onestart", "memory", "beyond", "allbars", "daily", "atr"))
        if key in self.cache_det: return self.cache_det[key]
        daily = "daily" in f
        B = self.B[daily]
        L, H = own.mirror(self.D.B["M15"], s), own.mirror(B[htf], s)
        st, flip, lows, snap, ext, anc = self.legs(htf, s, daily)
        nclosed = {tf: np.searchsorted(B[tf]["end"], L["end"], side="right") - 1 for tf in ("H1", "H4", "D")}
        ok = np.ones(len(L["c"]), bool)
        for tf in {htf, "H4", "D"}:
            j = nclosed[tf]
            ok &= (j >= 0) & (self.legs(tf, s, daily)[0][np.clip(j, 0, None)] == 1)
        J = nclosed[htf]
        atr = self.atr if "atr" in f else L["a"]
        h, l, c, o = L["h"], L["l"], L["c"], L["o"]
        lo_i = np.searchsorted(L["start"], H["start"]); hi_i = np.searchsorted(L["start"], H["end"])
        first_after = hi_i
        visits, seen = [], set()
        cur = None; vis = None; done = False; state_j = -2; top_h = None; form_i = -1

        def inbar(k):
            return lo_i[k] + int(np.argmax(h[lo_i[k]:hi_i[k]]))

        for u in range(len(c)):
            j = J[u]
            if j != state_j:
                top_h = flip[j] + int(np.argmax(H["h"][flip[j]:j+1])) if j >= 0 and st[j] == 1 else None
                state_j = j; form_i = -1
                if j >= 0:
                    s0 = first_after[j]
                    if s0 < u: form_i = s0 + int(np.argmax(h[s0:u]))
            if j >= 0 and u >= first_after[j] and (form_i < 0 or h[u] > h[form_i]):
                form_i = u
            lev = None
            if top_h is not None:
                formh = h[form_i] if form_i >= 0 else -np.inf
                if "lines" in f:
                    known = lows[:snap[j]]
                    e = ext[j]
                    if formh > H["h"][e]: q = known[-1] if known else None
                    else: q = next((x for x in reversed(known) if x < e), None)
                    if q is not None and q >= anc[j]:
                        kk = q + int(np.argmax(H["h"][q:j+1]))
                        if formh > H["h"][kk]: lev = (H["l"][q], formh, form_i, q)
                        else: lev = (H["l"][q], H["h"][kk], inbar(kk), q)
                else:
                    known = lows[:snap[j]]
                    if formh > H["h"][top_h]:
                        if known:
                            q = known[-1]; lev = (H["l"][q], formh, form_i, q)
                    else:
                        q = next((x for x in reversed(known) if x < top_h), None)
                        if q is not None:
                            kk = q + int(np.argmax(H["h"][q:j+1]))
                            lev = (H["l"][q], H["h"][kk], inbar(kk), q)
            if lev is not None and not lev[1] > lev[0]: lev = None
            key_now = None if lev is None else ((lev[2], lev[3]) if "onestart" in f else (lev[2],))
            if key_now != cur:
                if cur is not None and (vis is not None or done): seen.add(cur[0])
                cur = key_now; vis = None
                done = "memory" in f and cur is not None and cur[0] in seen
            if lev is None or done:
                continue
            a, z, ti, q = lev
            if u <= ti: continue
            wt = np.searchsorted(H["start"], L["start"][ti], side="right") - 1
            line = z - 0.786 * (z - a)
            if "allbars" in f: dead = j > wt and bool((H["c"][wt+1:j+1] < line).any())
            else: dead = j > wt and H["c"][j] < line
            if "beyond" in f and not dead:
                dead = l[ti+1:u+1].min() < a
                if not dead and "lines" in f:
                    after = H["l"][q+1:j+1]
                    dead = (len(after) and after.min() < a) or (u >= first_after[j] and l[first_after[j]:u+1].min() < a)
            if vis is None:
                if dead: done = True; continue
                if l[u] <= z - 0.5 * (z - a):
                    if ok[u]:
                        vis = dict(htf=htf, s=s, u=u, q=int(q), start=L["end"][u], end=L["end"][u], bars=[])
                        visits.append(vis)
                    else:
                        done = True; continue
                else:
                    continue
            elif dead:
                done = True; continue
            vis["end"] = L["end"][u]
            vis["bars"].append(dict(u=u, ok=bool(ok[u]), up=bool(u > 0 and c[u] > c[u-1] and c[u] > o[u]),
                                    a=a, z=z, c=c[u], L=line - 0.5 * atr[u], q=int(q), ti=int(ti), time=L["end"][u]))
        self.cache_det[key] = visits
        return visits

    def visits(self, f):
        return [v for htf in ("H4", "H1") for s in (1, -1) for v in self.detect(htf, s, f)]

    def fill(self, v, x):
        i = self.X.minute(x["time"])
        return None if i >= self.X.N else self.X.SIDE[v["s"]]["fill"][i]

    def buf(self, v, x):
        k = int(np.searchsorted(self.D.t, x["time"])) - 1
        return self.X.spread[k] + PIP

    def price_ok(self, v, x, f):
        if "nofilter" in f: return x["c"] > x["a"] - self.buf(v, x) and x["z"] > x["c"]
        return x["c"] > x["L"] and x["z"] > x["c"]

    def valid(self, v, x, f):
        if not self.price_ok(v, x, f): return False
        if "fill" in f and "retry" in f:
            p = self.fill(v, x)
            if p is None or not (x["a"] - self.buf(v, x) < p < x["z"]): return False
        return True

    def entries(self, f):
        out = []
        for v in self.visits(f):
            cand = [x for x in v["bars"][1:] if x["ok"] and x["up"]]
            if "retry" not in f: cand = cand[:1]
            x = next((x for x in cand if self.valid(v, x, f)), None)
            if x is None: continue
            out.append(dict(htf=v["htf"], s=v["s"], time=pd.Timestamp(x["time"]), start=v["start"], end=v["end"],
                            u=x["u"], q=x["q"], ti=x["ti"], vis=v, bar=x))
        d = pd.DataFrame(out)
        parts = []
        for y, (p, qq) in own.YEARS.items():
            z = d[(d.time >= p) & (d.time < qq)].sort_values(["time", "htf"], ascending=[True, "h4tie" not in f], kind="stable")
            keep, last = [], {}
            for r in z.itertuples():
                if r.s not in last or r.start > last[r.s]:
                    keep.append(r.Index); last[r.s] = r.end
                else:
                    last[r.s] = max(last[r.s], r.end)
            z = z.loc[keep].copy(); z["year"] = y
            parts.append(z)
        return pd.concat(parts, ignore_index=True)

    def exits(self, v, x, fill_rule):
        """{exit: dict(pips, R, k)} for an entry at bar x; an exit that cannot trade is absent."""
        s = v["s"]
        key = (s, v["htf"], x["u"], v["u"], float(x["a"]), float(x["z"]), float(x["L"]), fill_rule)
        if key in self.cache_exit: return self.cache_exit[key]
        X = self.X; S = X.SIDE[s]; out = {}
        p = X.places(v, x); i = X.minute(p["sig"])
        if i < X.N:
            px, C, z, q2, hard = S["fill"][i], x["c"], x["z"], p["q2"], p["hard"]["P2"]

            def put(name, stop, tg):
                if fill_rule and not (stop < px < tg[-1]): return
                res = [X.walk(s, i, stop, X.N, t) for t in tg]
                pips = np.mean([(r[0] - px) / PIP for r in res]) - EXTRA
                risk = (px - stop) / PIP
                out[name] = dict(pips=float(pips), R=float(pips / risk) if risk > 0 else np.nan,
                                 k=max(r[1] for r in res), fill=s * px, stop=s * stop)

            if C > x["L"]:
                put("X0", C - 1.5 * (C - x["L"]), [C + 0.2 * (z - C)])
            if S["o"][i] > hard:
                put("X1", hard, [q2, z] if q2 < z else [z])
                put("X2", hard, [z])
        self.cache_exit[key] = out
        return out

    def trades(self, f):
        E = self.entries(f)
        rows = []
        for r in E.itertuples():
            for name, q in self.exits(r.vis, r.bar, "fill" in f).items():
                rows.append(dict(exit=name, year=r.year, time=r.time, s=r.s, htf=r.htf, u=r.u, q=r.q, ti=r.ti, **q))
        return E, pd.DataFrame(rows)

    def random(self, E, f):
        rng = np.random.default_rng(3)
        tot = {(e, y, m): np.zeros(DRAWS) for e in EXITS for y in (1, 2) for m in ("pips", "R")}
        for r in E.itertuples():
            v = r.vis
            bars = [x for x in v["bars"][1:] if x["ok"] and x["time"] < np.datetime64(own.YEARS[r.year][1])
                    and self.valid(v, x, f) and self.X.minute(x["time"]) < self.X.N]
            res = [self.exits(v, x, "fill" in f) for x in bars]
            pick = rng.integers(len(bars), size=DRAWS)
            for e in EXITS:
                for m in ("pips", "R"):
                    A = np.array([np.nan_to_num(q[e][m]) if e in q else 0.0 for q in res])
                    tot[e, r.year, m] += A[pick]
        return tot


def metrics(d, y):
    a, b = own.YEARS[y]
    P = d.pips.values; e = d.sort_values("k", kind="stable").pips.values
    c = np.r_[0, np.cumsum(e)]
    return dict(n=len(d), per_week=round(len(d) / ((b - a).days / 7), 2), win=round(100 * (P > 0).mean(), 1),
                pips=round(P.sum()), worst=round(P.min()), maxdd=round(float((np.maximum.accumulate(c) - c).max())),
                R=round(float(d.R.sum()), 2), wo_best5=round(np.sort(P)[:-5].sum()))


def main():
    W = World()
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    # check: with every step off the detector and the entry list equal own.py
    a, b = own.all_visits(W.D), W.visits(OLD)
    assert len(a) == len(b) and all(x["htf"] == y["htf"] and x["s"] == y["s"] and x["u"] == y["u"] and x["end"] == y["end"]
                                    and len(x["bars"]) == len(y["bars"]) and all(p["a"] == q["a"] and p["z"] == q["z"] and p["ok"] == q["ok"]
                                    for p, q in zip(x["bars"], y["bars"])) for x, y in zip(a, b))
    ref = own.rows_for(a, "E2")
    E0 = W.entries(OLD)
    assert sorted(zip(ref.time, ref.s)) == sorted(zip(E0.time, E0.s))
    print("old reproduced: visits", len(a), "entries", E0.groupby("year").size().to_dict())

    # (b) ablation
    abl = []
    cfgs = [("old", OLD)] + [("only " + x, frozenset([x])) for x in STEPS] + \
           [(f"cum {i+1} {x}", frozenset(STEPS[:i+1])) for i, x in enumerate(STEPS)]
    for name, f in cfgs:
        E, T = W.trades(f)
        row = dict(config=name)
        for y in (1, 2):
            row[f"entries{y}"] = int((E.year == y).sum())
            for e in ("X0", "X1", "X2"):
                d = T[(T.exit == e) & (T.year == y)]
                row[f"{e}_n{y}"] = len(d); row[f"{e}_pips{y}"] = round(d.pips.sum())
        abl.append(row); print(name, flush=True)
    abl = pd.DataFrame(abl); abl.to_csv(HERE / "tables/ablation.csv", index=False)
    print(abl.to_string(index=False))

    # (a) old vs v2 with random
    main_rows, keep = [], {}
    for name, f in (("old", OLD), ("v2", V2)):
        E, T = W.trades(f); keep[name] = (E, T)
        R = W.random(E, f)
        T.drop(columns="k").round(3).to_csv(HERE / f"tables/trades_{name}.csv", index=False)
        for e in EXITS:
            for y in (1, 2):
                d = T[(T.exit == e) & (T.year == y)]
                row = dict(ver=name, exit=e, year=y, **metrics(d, y), no_trade=int((E.year == y).sum()) - len(d))
                for m in ("pips", "R"):
                    x = R[e, y, m]
                    row[f"rand_{m}"] = round(float(x.mean()), 1); row[f"p_{m}"] = round(float((x >= d[m].sum() - 1e-9).mean()), 3)
                main_rows.append(row)
    m = pd.DataFrame(main_rows); m.to_csv(HERE / "tables/main.csv", index=False)
    print(m.to_string(index=False))

    # (c) shared / only
    sh = []
    Eo, To = keep["old"]; En, Tn = keep["v2"]
    ko, kn = set(zip(Eo.s, Eo.time)), set(zip(En.s, En.time))
    for grp, ver, T, sel in (("shared (old exits)", "old", To, ko & kn), ("shared (v2 exits)", "v2", Tn, ko & kn),
                             ("only old", "old", To, ko - kn), ("only v2", "v2", Tn, kn - ko)):
        for y in (1, 2):
            row = dict(group=grp, year=y, entries=sum(1 for _, t in sel if own.YEARS[y][0] <= t < own.YEARS[y][1]))
            for e in EXITS:
                d = T[(T.exit == e) & (T.year == y) & np.array([(s, t) in sel for s, t in zip(T.s, T.time)])]
                row[f"{e}_n"] = len(d); row[f"{e}_pips"] = round(d.pips.sum()); row[f"{e}_win"] = round(100 * (d.pips > 0).mean(), 1)
            sh.append(row)
    sh = pd.DataFrame(sh); sh.to_csv(HERE / "tables/shared.csv", index=False)
    print(sh.to_string(index=False))

    # re-entries of an extended wave in v2
    En = En.sort_values("time").copy()
    En["again"] = En.duplicated(["s", "htf", "q"])
    for e in EXITS:
        j = Tn[Tn.exit == e].merge(En[["s", "time", "again"]], on=["s", "time"])
        print("v2 re-entries", e, j[j.again].groupby("year").pips.agg(["size", "sum"]).round().to_dict("index"))
    print("v2 entries by frame", En.groupby(["year", "htf"]).size().to_dict(), "buys", En[En.s > 0].groupby("year").size().to_dict())


if __name__ == "__main__":
    main()
