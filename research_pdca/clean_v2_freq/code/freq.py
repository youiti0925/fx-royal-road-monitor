"""python -B freq.py singles | combined W1,R1,...   (rules: ../PLAN.md). Data < 2024-02-01."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "clean_v2/code"))
import numpy as np, pandas as pd
import v2, own
from own import PIP

EXITS, DRAWS = ("X0", "X1"), 1000
BASE = dict(dirs=("wave", "H4", "D"), depth=0.5, frames=("H4", "H1"), reentry=1, ef="M15", two=False)
VAR = dict(D1=dict(dirs=("wave", "H4")), D2=dict(dirs=("wave", "D")), D3=dict(dirs=("wave",)),
           Z1=dict(depth=0.382), Z2=dict(depth=0.618), W1=dict(frames=("H4", "H1", "M30")),
           W2=dict(frames=("H4", "H2", "H1")), R1=dict(reentry=3), T1=dict(ef="M5"), T2=dict(two=True))
RANK = dict(H4=0, H2=1, H1=2, M30=3)


class World(v2.World):
    def __init__(self):
        super().__init__()
        m, B = self.D.m, self.B[True]
        for tf, dur, shift in (("M5", "5min", False), ("M30", "30min", False), ("H2", "2h", True)):
            t = m.t
            if shift: t = t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")
            dur = pd.Timedelta(dur)
            g = m.groupby(t.dt.floor(dur).values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
            start, end = pd.DatetimeIndex(g.index), pd.DatetimeIndex(g.index) + dur
            if shift:
                def utc(x):
                    return (x - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
                sat = start.dayofweek == 5
                start, end = utc(start), utc(end)
            d = {k: g[k].values.astype(float) for k in "ohlc"}
            d["start"], d["end"] = start.values.astype("datetime64[ns]"), end.values.astype("datetime64[ns]")
            if shift: d = {k: v[~sat] for k, v in d.items()}
            B[tf] = d
        self.det = {}

    def lg(self, tf, s):
        if (tf, s) not in self.cache_legs:
            self.cache_legs[tf, s] = v2.legs(own.mirror(self.B[True][tf], s))
        return self.cache_legs[tf, s]

    def det2(self, htf, s, dirs, depth, ef):
        """clean_v2 detector (all steps on) with direction set, touch depth and entry frame as arguments."""
        key = (htf, s, dirs, depth, ef)
        if key in self.det: return self.det[key]
        B = self.B[True]
        L, H = own.mirror(B[ef], s), own.mirror(B[htf], s)
        st, flip, lows, snap, ext, anc = self.lg(htf, s)
        need = {htf if x == "wave" else x for x in dirs}
        ncl = {tf: np.searchsorted(B[tf]["end"], L["end"], side="right") - 1 for tf in need | {htf}}
        ok = np.ones(len(L["c"]), bool)
        for tf in need:
            j = ncl[tf]
            ok &= (j >= 0) & (self.lg(tf, s)[0][np.clip(j, 0, None)] == 1)
        J = ncl[htf]
        atr = self.atr[np.clip(np.searchsorted(B["M15"]["end"], L["end"], side="right") - 1, 0, None)]
        h, l, c, o = L["h"], L["l"], L["c"], L["o"]
        lo_i = np.searchsorted(L["start"], H["start"]); first_after = hi_i = np.searchsorted(L["start"], H["end"])
        visits, seen = [], set()
        cur = None; vis = None; done = False; state_j = -2; form_i = -1
        for u in range(len(c)):
            j = J[u]
            if j != state_j:
                state_j = j; form_i = -1
                if j >= 0:
                    s0 = first_after[j]
                    if s0 < u: form_i = s0 + int(np.argmax(h[s0:u]))
            if j >= 0 and u >= first_after[j] and (form_i < 0 or h[u] > h[form_i]):
                form_i = u
            lev = None
            if j >= 0 and st[j] == 1:
                formh = h[form_i] if form_i >= 0 else -np.inf
                e, n = ext[j], snap[j]
                if formh > H["h"][e]: q = lows[n-1] if n else None
                else:
                    k = n - 1
                    while k >= 0 and lows[k] >= e: k -= 1
                    q = lows[k] if k >= 0 else None
                if q is not None and q >= anc[j]:
                    kk = q + int(np.argmax(H["h"][q:j+1]))
                    if formh > H["h"][kk]: lev = (H["l"][q], formh, form_i, q)
                    else: lev = (H["l"][q], H["h"][kk], lo_i[kk] + int(np.argmax(h[lo_i[kk]:hi_i[kk]])), q)
            if lev is not None and not lev[1] > lev[0]: lev = None
            key_now = None if lev is None else (lev[2], lev[3])
            if key_now != cur:
                if cur is not None and (vis is not None or done): seen.add(cur[0])
                cur = key_now; vis = None
                done = cur is not None and cur[0] in seen
            if lev is None or done: continue
            a, z, ti, q = lev
            if u <= ti: continue
            wt = np.searchsorted(H["start"], L["start"][ti], side="right") - 1
            line = z - 0.786 * (z - a)
            dead = j > wt and bool((H["c"][wt+1:j+1] < line).any())
            if not dead:
                dead = l[ti+1:u+1].min() < a
                if not dead:
                    after = H["l"][q+1:j+1]
                    dead = (len(after) and after.min() < a) or (u >= first_after[j] and l[first_after[j]:u+1].min() < a)
            if vis is None:
                if dead: done = True; continue
                if l[u] <= z - depth * (z - a):
                    if ok[u]:
                        vis = dict(htf=htf, s=s, u=u, q=int(q), start=L["end"][u], end=L["end"][u], bars=[])
                        visits.append(vis)
                    else:
                        done = True; continue
                else: continue
            elif dead:
                done = True; continue
            vis["end"] = L["end"][u]
            vis["bars"].append(dict(u=u, ok=bool(ok[u]), up=bool(u > 0 and c[u] > c[u-1] and c[u] > o[u]),
                                    a=a, z=z, c=c[u], L=line - 0.5 * atr[u], time=L["end"][u]))
        self.det[key] = visits
        return visits

    # ---- entry validity and exits (clean_v2 rules; places read from M15 and the signal time)
    def ok2(self, v, x):
        if not (x["c"] > x["a"] - self.buf(v, x) and x["z"] > x["c"]): return False
        p = self.fill(v, x)
        return p is not None and x["a"] - self.buf(v, x) < p < x["z"]

    def ex2(self, v, x):
        s = v["s"]
        key = (s, x["time"], float(x["a"]), float(x["z"]), float(x["c"]), float(x["L"]))
        if key in self.cache_exit: return self.cache_exit[key]
        X = self.X; S = X.SIDE[s]; M = S["M15"]; out = {}
        i = X.minute(x["time"])
        if i < X.N:
            px, C, a, z = S["fill"][i], x["c"], x["a"], x["z"]
            hard = a - self.buf(v, x)
            m = int(np.searchsorted(M["end"], x["time"], side="right")) - 1
            below = np.flatnonzero(M["l"][:m+1] <= a + 1e-9)
            ia = int(below[-1]) if len(below) else 0
            sw = S["sh"]; sw = sw[(sw >= ia) & (sw <= m - 5)]
            near = M["h"][sw][(M["h"][sw] > C + 1e-9) & (M["h"][sw] < z - 1e-9)]
            q2 = near.min() if len(near) else z

            def put(name, stop, tg):
                if not (stop < px < tg[-1]): return
                res = [X.walk(s, i, stop, X.N, t) for t in tg]
                pips = np.mean([(r[0] - px) / PIP for r in res]) - v2.EXTRA
                out[name] = dict(pips=float(pips), R=float(pips / ((px - stop) / PIP)), k=max(r[1] for r in res))

            if C > x["L"]: put("X0", C - 1.5 * (C - x["L"]), [C + 0.2 * (z - C)])
            if S["o"][i] > hard: put("X1", hard, [q2, z] if q2 < z else [z])
        self.cache_exit[key] = out
        return out

    @staticmethod
    def trig(v, two):
        b = v["bars"]
        return [x for n, x in enumerate(b) if n >= 1 and x["ok"] and x["up"] and (not two or (n >= 2 and b[n-1]["up"]))]

    def run(self, cfg):
        """-> (entry table after overlap rule, trades table, random draws, number of signals the overlap rule removed)"""
        cfg = dict(BASE, **cfg)
        rows = []
        for htf in cfg["frames"]:
            for s in (1, -1):
                for v in self.det2(htf, s, cfg["dirs"], cfg["depth"], cfg["ef"]):
                    x = next((x for x in self.trig(v, cfg["two"]) if self.ok2(v, x)), None)
                    if x is not None:
                        rows.append(dict(htf=htf, rank=RANK[htf], s=s, time=pd.Timestamp(x["time"]), start=v["start"], end=v["end"], vis=v, bar=x))
        d = pd.DataFrame(rows)
        parts, blocked = [], {}
        for y, (p, qq) in own.YEARS.items():
            z = d[(d.time >= p) & (d.time < qq)].sort_values(["time", "rank"], kind="stable")
            keep, last = [], {}
            for r in z.itertuples():
                if r.s not in last or r.start > last[r.s]:
                    keep.append(r.Index); last[r.s] = r.end
                else:
                    last[r.s] = max(last[r.s], r.end)
            blocked[y] = len(z) - len(keep)
            z = z.loc[keep].copy(); z["year"] = y
            parts.append(z)
        E = pd.concat(parts, ignore_index=True)

        trades = []
        rng = np.random.default_rng(3)
        tot = {(e, y, m): np.zeros(DRAWS) for e in EXITS for y in (1, 2) for m in ("pips", "R", "n")}
        for r in E.itertuples():
            v = r.vis; end = np.datetime64(own.YEARS[r.year][1])
            pool = [x for x in v["bars"][1:] if x["ok"] and x["time"] < end and self.ok2(v, x)]
            res = [self.ex2(v, x) for x in pool]
            pick = rng.random(DRAWS)
            cands = self.trig(v, cfg["two"])
            for e in EXITS:
                x, after, count = r.bar, -1, 0
                while x is not None and count < cfg["reentry"]:
                    q = self.ex2(v, x).get(e)
                    if q is None: break
                    trades.append(dict(exit=e, year=r.year, time=pd.Timestamp(x["time"]), s=r.s, htf=r.htf, nth=count + 1, **q))
                    # random: any eligible bar of the visit that could have been taken at this point
                    idx = [n for n, b in enumerate(pool) if self.X.minute(b["time"]) > after]
                    if idx:
                        sel = np.array(idx)[(pick * len(idx)).astype(int)]
                        for m in ("pips", "R"):
                            tot[e, r.year, m] += np.array([res[n][e][m] if e in res[n] else 0.0 for n in range(len(pool))])[sel]
                        tot[e, r.year, "n"] += np.array([e in res[n] for n in range(len(pool))], float)[sel]
                    after, count = q["k"], count + 1
                    x = next((b for b in cands if self.X.minute(b["time"]) > after and b["time"] < end
                              and self.ok2(v, b) and e in self.ex2(v, b)), None)
                    pick = rng.random(DRAWS) if x is not None and count < cfg["reentry"] else pick
        return E, pd.DataFrame(trades), tot, blocked


def table(name, T, tot, rows):
    for e in EXITS:
        for y in (1, 2):
            d = T[(T.exit == e) & (T.year == y)]
            row = dict(ver=name, exit=e, year=y, **v2.metrics(d, y))
            row["per_trade"] = round(d.pips.mean(), 1)
            for m in ("pips", "R"):
                x = tot[e, y, m]
                row[f"rand_{m}"] = round(float(x.mean()), 1); row[f"p_{m}"] = round(float((x >= d[m].sum() - 1e-9).mean()), 3)
            rows.append(row)


def flags(T, tot, baseT):
    out, fake = {}, np.zeros(DRAWS, bool)
    for e in EXITS:
        real, sim = True, np.ones(DRAWS, bool)
        for y in (1, 2):
            d = T[(T.exit == e) & (T.year == y)]
            half = 0.5 * baseT[(baseT.exit == e) & (baseT.year == y)].pips.mean()
            a = tot[e, y, "pips"]; n = np.maximum(tot[e, y, "n"], 1)
            real &= bool(d.pips.sum() > 0 and d.pips.sum() > a.mean() and d.pips.mean() >= half)
            sim &= (a > 0) & (a > a.mean()) & (a / n >= half)
        out[e] = real; fake |= sim
    return out, float(fake.mean())


def main():
    mode = sys.argv[1]
    W = World()
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    E0, T0, tot0, bl0 = W.run({})
    ref = W.__class__.__mro__[1].entries(W, v2.V2)
    assert sorted(zip(ref.time, ref.s, ref.htf)) == sorted(zip(E0.time, E0.s, E0.htf))
    print("base = clean v2 entries:", E0.groupby("year").size().to_dict())
    base_keys = set(zip(E0.s, E0.time))
    if mode == "singles":
        todo = [("base", {})] + list(VAR.items())
    else:
        cfg = {}
        for x in sys.argv[2].split(","):
            for k, v in VAR[x].items():
                cfg[k] = tuple(sorted(set(cfg.get(k, BASE[k])) | set(v), key=RANK.get)) if k == "frames" else v
        print("combined", cfg)
        todo = [("base", {}), ("combined", cfg)]
    rows, info, expected = [], [], 0.0
    for name, cfg in todo:
        E, T, tot, bl = (E0, T0, tot0, bl0) if name == "base" else W.run(cfg)
        table(name, T, tot, rows)
        fl, ch = flags(T, tot, T0)
        if name != "base": expected += ch
        new = np.array([(s, t) not in base_keys for s, t in zip(T.s, T.time)])
        more = all((E.year == y).sum() > (E0.year == y).sum() for y in (1, 2))
        for y in (1, 2):
            r = dict(ver=name, year=y, entries=int((E.year == y).sum()), blocked_by_overlap=bl[y], flag_X0=fl["X0"], flag_X1=fl["X1"],
                     more_entries=more, chance_flag=round(ch, 3), frames=str(E[E.year == y].htf.value_counts().to_dict()))
            for e in EXITS:
                sel = (T.exit == e) & (T.year == y)
                r[f"{e}_new_n"] = int((sel & new).sum()); r[f"{e}_new_pips"] = round(T[sel & new].pips.sum())
            info.append(r)
        print(name, flush=True)
        if name in ("base", "combined"): T.drop(columns="k").to_csv(HERE / f"tables/trades_{name}.csv", index=False)
    m = pd.DataFrame(rows); i = pd.DataFrame(info)
    tag = "singles" if mode == "singles" else "combined"
    m.to_csv(HERE / f"tables/{tag}.csv", index=False); i.to_csv(HERE / f"tables/{tag}_info.csv", index=False)
    print(m.to_string(index=False)); print(i.to_string(index=False))
    if mode == "singles": print("expected flags by chance over", len(VAR), "variants:", round(expected, 2))


if __name__ == "__main__":
    main()
