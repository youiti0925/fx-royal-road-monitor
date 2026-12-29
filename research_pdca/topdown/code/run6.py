"""EXPERIMENT (実験). Totals of ../PREREG_v6.md. python -B run6.py D|B|S"""
from v6 import *

SEED, DRAWS = 20261229, 1000
EXITS = ("x1", "x2", "x3")
GROUPS = (("E-break", "S+H"), ("E-retest", "S"), ("E-retest", "H"))
TAB = HERE / "tables/v6"


class World:
    def __init__(self, sc):
        m, m5 = load()
        self.m5 = m5
        self.M = M = Market(m, m5)
        q = M.q
        self.px = {1: (q["BidOpen"], q["BidHigh"], q["BidLow"], q["BidClose"]),
                   -1: (-q["AskOpen"], -q["AskLow"], -q["AskHigh"], -q["AskClose"])}
        self.W = build(m5, sc)
        self.sc, self.days = sc, self.W["cfg"]["days"]
        wd, day = M.wd, M.day
        # per M5 bar: end index of the time limit
        k = np.searchsorted(wd, day, side="right") + self.days - 1
        inside = k < len(wd)
        self.lim = np.where(inside, np.searchsorted(day, wd[np.minimum(k, len(wd) - 1)], side="right"), len(day))
        self.timed = inside
        self.F, self.sig = {}, {}
        for v, body in (("S", 1.0), ("H", 0.5)):
            F = {}
            self.sig[v] = resolve2(generate6(self.W, body, F), M)
            self.F[v] = F

    def first(self, s, i, end, stop, tg):
        o, h, l, c = self.px[s]
        a, step = i, 256
        while a < end:
            b = min(end, a + step)
            hit = (l[a:b] <= stop) | (h[a:b] >= tg)
            if hit.any():
                k = a + int(np.argmax(hit))
                if l[k] <= stop: return k, min(stop, o[k]), "stop"
                return k, tg, "target"
            a, step = b, step * 4
        return end - 1, c[end - 1], None

    def walk(self, s, i, entry, stop, T1, T2, mode):
        end, lim = int(self.lim[i]), "time" if self.timed[i] else "data end"
        k, ex, how = self.first(s, i, end, stop, T2 if mode == "x2" else T1)
        how = how or lim
        if mode != "x3" or how != "target": return (ex - entry) / PIP - 0.5, k, how
        o, h, l, c = self.px[s]
        if h[k] >= T2: k2, ex2, h2 = k, T2, "target"
        else:
            k2, ex2, h2 = self.first(s, k + 1, end, entry, T2)
            if h2 is None: ex2, h2, k2 = (c[end - 1], lim, end - 1)
        return ((ex + ex2) / 2 - entry) / PIP - 0.5, k2, "T1+" + ("entry stop" if h2 == "stop" else "T2" if h2 == "target" else h2)

    def first_v(self, s, a, end, stop, tg):
        """vectorised first(): arrays of starts; returns (bar, price, hit 0 none / 1 stop / 2 target)."""
        o, h, l, c = self.px[s]
        n = len(a)
        k, ex, how = end - 1, c[end - 1].copy(), np.zeros(n, int)
        todo = np.nonzero(a < end)[0]
        pos, step = a.copy(), 64
        while len(todo):
            idx = np.minimum(pos[todo, None] + np.arange(step), end[todo, None] - 1)
            hit = (l[idx] <= stop[todo, None]) | (h[idx] >= tg[todo, None])
            got = hit.any(axis=1)
            t = todo[got]
            q = idx[got, np.argmax(hit[got], axis=1)]
            st = l[q] <= stop[t]
            k[t] = q; ex[t] = np.where(st, np.minimum(stop[t], o[q]), tg[t]); how[t] = np.where(st, 1, 2)
            todo = todo[~got]
            pos[todo] += step
            todo = todo[pos[todo] < end[todo]]
            step = min(step * 4, 1024)
        return k, ex, how

    def walk_v(self, s, i, entry, stop, T1, T2, mode):
        end = self.lim[i]
        k, ex, how = self.first_v(s, i, end, stop, T2 if mode == "x2" else T1)
        pips = (ex - entry) / PIP - 0.5
        if mode != "x3": return pips
        h = self.px[s][1]
        half = how == 2
        ex2 = ex.copy()
        now = half & (h[k] >= T2)
        ex2[now] = T2[now]
        rest = np.nonzero(half & ~now)[0]
        if len(rest):
            _, e2, _ = self.first_v(s, k[rest] + 1, end[rest], entry[rest], T2[rest])
            ex2[rest] = e2
        pips[half] = ((ex[half] + ex2[half]) / 2 - entry[half]) / PIP - 0.5
        return pips

    def book(self, sigs, mode, rr):
        out, busy = [], {}
        for x in sigs:
            if not x["valid"] or (rr and not x["rr"] >= 2): continue
            if x["m5"] <= busy.get(x["leg"], -1): continue
            p, k, how = self.walk(x["s"], x["m5"], x["entry"], x["stop"], x["T1"], x["T2"], mode)
            busy[x["leg"]] = k
            out.append(dict(sig=x, pips=float(p), exit_i=k, how=how))
        return out

    def pool(self, filt):
        P = self.W[1]["P"]
        M = self.M
        tr = trend(self.W, P["end"]) if filt else None
        out = {1: ([], []), -1: ([], [])}
        for g in self.W["legs"]:
            i = np.arange(g["from"], min(g["end"], len(P["c"]) - 1))
            if filt: i = i[tr[i] == g["s"]]
            k = np.searchsorted(M.t1, P["end"][i])
            k = k[k < len(M.t1)]
            out[g["s"]][0].append(np.searchsorted(M.t, M.t1[k], side="right") - 1)
            out[g["s"]][1].append(M.ask[k] if g["s"] > 0 else -M.bid[k])
        return {s: (np.concatenate(v[0]).astype(int), np.concatenate(v[1])) for s, v in out.items()}


def stats(p, when, weeks):
    n = len(p)
    if not n: return dict(trades=0)
    w, l = p[p > 0], p[p <= 0]
    aw, al = (w.mean() if len(w) else np.nan), (-l.mean() if len(l) else np.nan)
    y1 = when < pd.Timestamp("2023-02-01")
    d = dict(trades=n, wins=len(w), losses=len(l), win_pct=100 * len(w) / n, breakeven_pct=100 * al / (aw + al) if len(w) and len(l) else np.nan,
             net_pips=p.sum(), yen=p.sum() * 100, avg_win=aw, avg_loss=-al, median=np.median(p), per_week=n / weeks, per_day=n / weeks / 5,
             without_best5=p.sum() - np.sort(p)[::-1][:5].sum())
    for nm, mm in (("y1", y1), ("y2", ~y1)):
        d.update({f"{nm}_trades": int(mm.sum()), f"{nm}_wins": int((p[mm] > 0).sum()), f"{nm}_net": p[mm].sum()})
    return d


def main(sc):
    W = World(sc)
    weeks = int(((W.M.wd >= np.datetime64("2022-02-11")) & (W.M.wd < np.datetime64("2024-02-01"))).sum()) / 5
    filts = ("filter", "none") if W.W["cfg"]["filt"] else ("none",)
    rng = np.random.default_rng(SEED)
    rows, trades, funnel = [], [], []
    for v in ("S", "H"):
        funnel += [dict(entry="all", version=v, step=k, n=n) for k, n in W.F[v].items()]
    for fl in filts:
        pool = W.pool(fl == "filter")
        for et, ver in GROUPS:
            v = "S" if ver == "S+H" else ver
            sigs = [x for x in W.sig[v] if x["v"] == et and (fl == "none" or x["trend_ok"])]
            for nm, n in (("signals with an entry bar", len(sigs)), ("entry between stop and T2", sum(x["valid"] for x in sigs)),
                          ("K56: T1 >= 2 x stop", sum(bool(x["valid"] and x["rr"] >= 2) for x in sigs))):
                funnel.append(dict(entry=et, version=ver, step=f"{fl}: {nm}", n=n))
            for rr in (True, False):
                for mode in EXITS:
                    bk = W.book(sigs, mode, rr)
                    p = np.array([t["pips"] for t in bk]); when = pd.DatetimeIndex([t["sig"]["when"] for t in bk])
                    tot = np.zeros(DRAWS)
                    if bk:
                        X = [t["sig"] for t in bk]
                        sd = np.array([x["s"] for x in X]); e = np.array([x["entry"] for x in X])
                        ds, d1, d2 = (np.array([x[a_] - x[b_] for x in X]) for a_, b_ in (("entry", "stop"), ("T1", "entry"), ("T2", "entry")))
                        # vectorised walk must equal the scalar walk on the real trades
                        for s in (1, -1):
                            q = sd == s
                            if q.any():
                                ii = np.array([x["m5"] for x in X])[q]
                                chk = W.walk_v(s, ii, e[q], (e - ds)[q], (e + d1)[q], (e + d2)[q], mode)
                                assert np.allclose(chk, p[q]), ("walk differs", sc, et, mode)
                        for n, x in enumerate(X):
                            ii, px = pool[x["s"]]
                            q = rng.integers(0, len(ii), DRAWS)
                            px = px[q]
                            tot += W.walk_v(x["s"], ii[q], px, px - ds[n], px + d1[n], px + d2[n], mode)
                    r = dict(scale=sc, filter=fl, entry=et, version=ver, K56="skip" if rr else "no-RR", exit=mode, **stats(p, when, weeks))
                    if len(p): r.update(rand_mean=tot.mean(), p=float((tot >= p.sum() - 1e-9).mean()))
                    rows.append(r)
                    for t in bk:
                        x = t["sig"]; s = x["s"]
                        trades.append(dict(scale=sc, filter=fl, entry_type=et, version=ver, K56=r["K56"], exit=mode, entry_jst=jst(x["when"]), side="buy" if s > 0 else "sell",
                                           entry=s * x["entry"], stop=s * x["stop"], T1=s * x["T1"], T2=s * x["T2"], rr=x["rr"],
                                           exit_jst=jst(W.M.t[t["exit_i"]]), how=t["how"], pips=t["pips"], yen=t["pips"] * 100))
                    print(sc, fl, et, ver, "rr" if rr else "no-RR", mode, len(p), round(float(p.sum()), 1), r.get("p"), flush=True)
    TAB.mkdir(exist_ok=True)
    pd.DataFrame(rows).round(3).to_csv(TAB / f"results_{sc}.csv", index=False)
    pd.DataFrame(trades).round(3).to_csv(TAB / f"trades_{sc}.csv", index=False)
    pd.DataFrame(funnel).to_csv(TAB / f"funnel_{sc}.csv", index=False)
    if sc == "D":
        v5 = pd.read_csv(HERE / "tables/v5/trades.csv")
        mine = pd.read_csv(TAB / "trades_D.csv")[v5.columns]
        old = pd.read_csv(HERE / "tables/v5/results.csv"); new = pd.read_csv(TAB / "results_D.csv")
        pd.testing.assert_frame_equal(v5, mine, check_dtype=False)
        assert np.allclose(old.net_pips.fillna(0), new.net_pips.fillna(0)) and np.allclose(old.p.fillna(0), new.p.fillna(0))
        print("MUST-PASS v6: D reproduces v5 (trade list, net pips and p identical)")


if __name__ == "__main__":
    main(sys.argv[1])
