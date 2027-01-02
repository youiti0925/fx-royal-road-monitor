"""EXPERIMENT (実験; no study_gate.py). Totals of ../PREREG_v4.md. python -B run.py"""
from td2 import *

SEED, DRAWS = 20261229, 1000
EXITS = ("x1", "x2", "x3")
V5 = "v5" in sys.argv
if V5: from td5 import generate5 as generate2          # python -B run.py v5
TAB = HERE / ("tables/v5" if V5 else "tables")
GROUPS = (("E-break", "S+H"), ("E-retest", "S"), ("E-retest", "H"))


class World:
    def __init__(self):
        m, m5 = load()
        self.B, self.S = prepare(m5)
        self.M = M = Market(m, m5)
        q = M.q
        self.px = {1: (q["BidOpen"], q["BidHigh"], q["BidLow"], q["BidClose"]),
                   -1: (-q["AskOpen"], -q["AskLow"], -q["AskHigh"], -q["AskClose"])}
        self.end = {}
        self.legs = legs_of(self.S)
        self.F, self.sig = {}, {}
        for v, body in (("S", 1.0), ("H", 0.5)):
            F = {}
            self.sig[v] = resolve2(generate2(self.S, self.legs, body=body, F=F)[0], M)
            self.F[v] = F

    def limit(self, i):
        d = self.M.day[i]
        if d not in self.end:
            k = int(np.searchsorted(self.M.wd, d, side="right")) + 19
            self.end[d] = (int(np.searchsorted(self.M.day, self.M.wd[k], side="right")), "time") if k < len(self.M.wd) else (len(self.M.day), "data end")
        return self.end[d]

    def first(self, s, i, end, stop, tg):
        """(M5 bar, exit price, how): first touch, both in one bar = stop, gap through stop = open."""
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
        """(pips after 0.5 cost, last M5 bar, how)."""
        end, lim = self.limit(i)
        k, ex, how = self.first(s, i, end, stop, T2 if mode == "x2" else T1)
        how = how or lim
        if mode != "x3" or how != "target": return (ex - entry) / PIP - 0.5, k, how
        o, h, l, c = self.px[s]
        if h[k] >= T2: k2, ex2, h2 = k, T2, "target"
        else:
            k2, ex2, h2 = self.first(s, k + 1, end, entry, T2)
            if h2 is None: ex2, h2, k2 = (c[end - 1], lim, end - 1)
        return ((ex + ex2) / 2 - entry) / PIP - 0.5, k2, "T1+" + ("entry stop" if h2 == "stop" else "T2" if h2 == "target" else h2)

    def book(self, sigs, mode, rr):
        out, busy = [], {}
        for x in sigs:
            if not x["valid"] or (rr and not x["rr"] >= 2): continue
            if x["m5"] <= busy.get(x["leg"], -1): continue
            p, k, how = self.walk(x["s"], x["m5"], x["entry"], x["stop"], x["T1"], x["T2"], mode)
            busy[x["leg"]] = k
            out.append(dict(sig=x, pips=float(p), exit_i=k, how=how))
        return out


def stats(p, when, weeks):
    n = len(p)
    if not n: return dict(trades=0)
    w, l = p[p > 0], p[p <= 0]
    aw, al = (w.mean() if len(w) else np.nan), (-l.mean() if len(l) else np.nan)
    y1 = when < pd.Timestamp("2023-02-01")
    d = dict(trades=n, wins=len(w), losses=len(l), win_pct=100 * len(w) / n, breakeven_pct=100 * al / (aw + al) if len(w) and len(l) else np.nan,
             net_pips=p.sum(), yen=p.sum() * 100, avg_win=aw, avg_loss=-al, median=np.median(p), per_week=n / weeks, without_best=p.sum() - p.max())
    for nm, mm in (("y1", y1), ("y2", ~y1)):
        d.update({f"{nm}_trades": int(mm.sum()), f"{nm}_wins": int((p[mm] > 0).sum()), f"{nm}_net": p[mm].sum()})
    return d


def main():
    W = World()
    H1 = W.S[1]["b"]["H1"]
    weeks = int(((W.M.wd >= np.datetime64("2022-02-11")) & (W.M.wd < np.datetime64("2024-02-01"))).sum()) / 5
    pool = {1: [], -1: []}
    for g in W.legs:
        for i in range(g["from"], min(g["end"], len(H1["c"]) - 1)):
            e = W.M.entry(pd.Timestamp(H1["end"][i]), g["s"])
            if e: pool[g["s"]].append((e[0], e[1]))
    print("weeks", weeks, "random pool hours buy/sell", len(pool[1]), len(pool[-1]))
    rng = np.random.default_rng(SEED)
    rows, trades, funnel = [], [], []
    for et, ver in GROUPS:
        v = "S" if ver == "S+H" else ver
        sigs = [x for x in W.sig[v] if x["v"] == et]
        funnel.append(dict(entry=et, version=ver, step="signals with an entry bar", n=len(sigs)))
        funnel.append(dict(entry=et, version=ver, step="entry between stop and T2", n=sum(x["valid"] for x in sigs)))
        funnel.append(dict(entry=et, version=ver, step="K56: T1 >= 2 x stop", n=sum(bool(x["valid"] and x["rr"] >= 2) for x in sigs)))
        for rr in (True, False):
            for mode in EXITS:
                bk = W.book(sigs, mode, rr)
                p = np.array([t["pips"] for t in bk]); when = pd.DatetimeIndex([t["sig"]["when"] for t in bk])
                tot = np.zeros(DRAWS)
                for t in bk:
                    x = t["sig"]; s = x["s"]; ds, d1, d2 = x["entry"] - x["stop"], x["T1"] - x["entry"], x["T2"] - x["entry"]
                    for n, q in enumerate(rng.integers(0, len(pool[s]), DRAWS)):
                        i, px = pool[s][q]
                        tot[n] += W.walk(s, i, px, px - ds, px + d1, px + d2, mode)[0]
                r = dict(entry=et, version=ver, K56="skip" if rr else "no-RR", exit=mode, **stats(p, when, weeks))
                if len(p): r.update(rand_mean=tot.mean(), p=float((tot >= p.sum() - 1e-9).mean()))
                rows.append(r)
                for t in bk:
                    x = t["sig"]; s = x["s"]
                    trades.append(dict(entry_type=et, version=ver, K56=r["K56"], exit=mode, entry_jst=jst(x["when"]), side="buy" if s > 0 else "sell",
                                       entry=s * x["entry"], stop=s * x["stop"], T1=s * x["T1"], T2=s * x["T2"], rr=x["rr"],
                                       exit_jst=jst(W.M.t[t["exit_i"]]), how=t["how"], pips=t["pips"], yen=t["pips"] * 100))
                print(et, ver, "rr" if rr else "no-RR", mode, len(p), round(float(p.sum()), 1), flush=True)
    for v in ("S", "H"):
        funnel = [dict(entry="all", version=v, step=k, n=n) for k, n in W.F[v].items()] + funnel
    pd.DataFrame(rows).round(3).to_csv(TAB / "results.csv", index=False)
    pd.DataFrame(trades).round(3).to_csv(TAB / "trades.csv", index=False)
    pd.DataFrame(funnel).to_csv(TAB / "funnel.csv", index=False)


if __name__ == "__main__":
    main()
