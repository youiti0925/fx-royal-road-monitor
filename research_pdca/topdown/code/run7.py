"""EXPERIMENT (実験). ../PREREG_v7.md. python -B run7.py B|S  |  run7.py check B|S"""
from run6 import *

TAB7 = HERE / "tables/v7"
CRASH = (("crash-v6", True), ("crash-off", False))
HEAD = dict(crash="crash-v6", filter="filter", entry="E-retest", version="S", K56="K56-T2", exit="x3")
TESTS = dict(T2=lambda x: x["T2"] - x["entry"] >= 2 * (x["entry"] - x["stop"]), T1=lambda x: x["rr"] >= 2)


def trend7(W, T):
    """+1 / -1 / 0: close vs 20-bar average and the average vs 5 bars earlier, last closed higher-TF bar."""
    F = W["B"][W["cfg"]["filt"]]
    c = F["c"]; ma = pd.Series(c).rolling(20).mean()
    up = ((c > ma) & (ma > ma.shift(5))).values; dn = ((c < ma) & (ma < ma.shift(5))).values
    j = np.searchsorted(F["end"], T, side="right") - 1
    return np.where(j >= 0, up[np.maximum(j, 0)].astype(int) - dn[np.maximum(j, 0)].astype(int), 0)


def mark(W, sigs):
    if sigs:
        for x, t in zip(sigs, trend7(W, np.array([x["T"].to_datetime64() for x in sigs], dtype="datetime64[ns]"))):
            x["trend_ok"] = bool(t == x["s"])
    return sigs


class World7(World):
    def __init__(self, sc):
        super().__init__(sc)
        self.sig7, self.F7 = {}, {}
        for cr, on in CRASH:
            for v, body in (("S", 1.0), ("H", 0.5)):
                F = {}
                self.sig7[cr, v] = mark(self.W, resolve2(generate6(self.W, body, F, crash_on=on), self.M))
                self.F7[cr, v] = F

    def pool7(self, filt):
        P, M = self.W[1]["P"], self.M
        tr = trend7(self.W, P["end"]) if filt else None
        out = {1: ([], []), -1: ([], [])}
        for g in self.W["legs"]:
            i = np.arange(g["from"], min(g["end"], len(P["c"]) - 1))
            if filt: i = i[tr[i] == g["s"]]
            k = np.searchsorted(M.t1, P["end"][i]); k = k[k < len(M.t1)]
            out[g["s"]][0].append(np.searchsorted(M.t, M.t1[k], side="right") - 1)
            out[g["s"]][1].append(M.ask[k] if g["s"] > 0 else -M.bid[k])
        return {s: (np.concatenate(v[0]).astype(int), np.concatenate(v[1])) for s, v in out.items()}


def find(W, t):
    """the signal object behind a row of trades csv."""
    s = 1 if t.side == "buy" else -1
    v = "S" if "S" in t.version else "H"
    return next(u for u in W.sig7[t.crash, v] if u["v"] == t.entry_type and u["s"] == s and jst(u["when"]) == t.entry_jst)


def main(sc):
    W = World7(sc)
    weeks = int(((W.M.wd >= np.datetime64("2022-02-11")) & (W.M.wd < np.datetime64("2024-02-01"))).sum()) / 5
    rng = np.random.default_rng(SEED)
    rows, trades, funnel = [], [], []
    for (cr, v), F in W.F7.items():
        funnel += [dict(crash=cr, filter="-", entry="all", version=v, step=k, n=n) for k, n in F.items()]
    pools = {fl: W.pool7(fl == "filter") for fl in ("filter", "none")}
    for cr, _ in CRASH:
        for fl in ("filter", "none"):
            pool = pools[fl]
            for et, ver in GROUPS:
                v = "S" if ver == "S+H" else ver
                base = [x for x in W.sig7[cr, v] if x["v"] == et and x["valid"] and (fl == "none" or x["trend_ok"])]
                for k56 in ("K56-T2", "K56-T1", "no-RR"):
                    sigs = base if k56 == "no-RR" else [x for x in base if TESTS[k56[-2:]](x)]
                    funnel.append(dict(crash=cr, filter=fl, entry=et, version=ver, step=f"signals after {k56}", n=len(sigs)))
                    for mode in EXITS:
                        bk = W.book(sigs, mode, False)
                        p = np.array([t["pips"] for t in bk]); when = pd.DatetimeIndex([t["sig"]["when"] for t in bk])
                        tot = np.zeros(DRAWS)
                        X = [t["sig"] for t in bk]
                        for n, x in enumerate(X):
                            ii, px = pool[x["s"]]
                            q = rng.integers(0, len(ii), DRAWS); px = px[q]
                            tot += W.walk_v(x["s"], ii[q], px, px - (x["entry"] - x["stop"]), px + (x["T1"] - x["entry"]), px + (x["T2"] - x["entry"]), mode)
                        key = dict(scale=sc, crash=cr, filter=fl, entry=et, version=ver, K56=k56, exit=mode)
                        r = dict(key, headline=all(key[a] == b for a, b in HEAD.items()), **stats(p, when, weeks))
                        if len(p): r.update(rand_mean=tot.mean(), p=float((tot >= p.sum() - 1e-9).mean()))
                        rows.append(r)
                        for t in bk:
                            x = t["sig"]; s = x["s"]
                            trades.append(dict(scale=sc, crash=cr, filter=fl, entry_type=et, version=ver, K56=k56, exit=mode, entry_jst=jst(x["when"]),
                                               side="buy" if s > 0 else "sell", entry=s * x["entry"], stop=s * x["stop"], T1=s * x["T1"], T2=s * x["T2"],
                                               rr_T1=x["rr"], rr_T2=(x["T2"] - x["entry"]) / (x["entry"] - x["stop"]),
                                               exit_jst=jst(W.M.t[t["exit_i"]]), how=t["how"], pips=t["pips"], yen=t["pips"] * 100))
    TAB7.mkdir(exist_ok=True)
    pd.DataFrame(rows).round(3).to_csv(TAB7 / f"results_{sc}.csv", index=False)
    pd.DataFrame(trades).round(3).to_csv(TAB7 / f"trades_{sc}.csv", index=False)
    pd.DataFrame(funnel).to_csv(TAB7 / f"funnel_{sc}.csv", index=False)
    print(sc, "rows", len(rows), "trade rows", len(trades))


def check(sc):
    W = World7(sc)
    t = pd.read_csv(TAB7 / f"trades_{sc}.csv")
    keys = sorted({(r.crash, r.entry_jst, 1 if r.side == "buy" else -1, r.entry_type, v) for r in t.itertuples() for v in (["S", "H"] if r.version == "S+H" else [r.version])})
    pick = np.sort(np.random.default_rng(SEED).choice(len(keys), min(30, len(keys)), replace=False))
    bad, out, cache = 0, [], {}
    for q in pick:
        cr, when, s, et, v = keys[q]
        x = next(u for u in W.sig7[cr, v] if u["v"] == et and u["s"] == s and jst(u["when"]) == when)
        if x["T"] not in cache:
            cut = W.m5[W.m5.t < x["T"]].reset_index(drop=True)
            assert cut.t.max() < x["T"]
            cache[x["T"]] = build(cut, sc)
        C = cache[x["T"]]
        got = mark(C, [u for u in generate6(C, 1.0 if v == "S" else 0.5, crash_on=cr == "crash-v6") if u["v"] == et and u["s"] == s and u["T"] == x["T"]])
        same = (len(got) == 1 and all(np.isclose(got[0][k], x[k]) for k in ("neck", "stop", "T1m", "H", "L"))
                and got[0]["lows"] == x["lows"] and got[0]["trend_ok"] == x["trend_ok"])
        bad += not same
        out.append(dict(crash=cr, entry_jst=when, side=s, entry=et, version=v, identical=bool(same)))
    pd.DataFrame(out).to_csv(TAB7 / f"cutoff_{sc}.csv", index=False)
    print(sc, "cut-off check: signals", len(pick), "of", len(keys), "mismatches", bad)


if __name__ == "__main__":
    check(sys.argv[2]) if sys.argv[1] == "check" else main(sys.argv[1])
