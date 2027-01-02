"""python -B count.py big|small ; python -B count.py table   (rules: ../PREREG.md). EXPERIMENT; study_gate not passed."""
import zlib
from common import *

EXTRA, DRAWS, NPOOL = 0.5, 1000, 600
YEARS = own.YEARS
D_ = own.Data(own.load()); K_ = own.Walk(D_); MT = D_.t; N = len(MT)
assert MT.max() < np.datetime64("2024-02-01")
M = {}
for s in (1, -1):
    inn, out = (K_.ask, K_.bid) if s > 0 else (K_.bid, K_.ask)
    o, h, l, c = out
    M[s] = dict(fill=s * inn[0], o=s * o, h=s * (h if s > 0 else l), l=s * (l if s > 0 else h), c=s * c)
_tr = {}


def trade(s, tau, stop, tg):
    """stop, tg in mirrored (price*side) units; tg None = 1:1. None = no trade."""
    key = (s, tau, round(float(stop), 4), None if tg is None else round(float(tg), 4))
    if key in _tr: return _tr[key]
    X = M[s]; i = int(np.searchsorted(MT, tau)); res = None
    if i < N:
        px = X["fill"][i]; t = px + (px - stop) if tg is None else tg
        if X["o"][i] > stop and px > stop and t > px:
            a, step, k = i, 3000, None
            while a < N:
                b = min(N, a + step); m = (X["l"][a:b] <= stop + 1e-9) | (X["h"][a:b] >= t - 1e-9)
                if m.any(): k = a + int(np.argmax(m)); break
                a, step = b, step * 4
            if k is None: k, ex, how = N - 1, X["c"][N - 1], "end"
            elif X["l"][k] <= stop + 1e-9: ex, how = min(X["o"][k], stop), "stop"
            else: ex, how = t, "target"
            res = dict(pips=(ex - px) / PIP - EXTRA, k=k, i=i, how=how, sd=(px - stop) / PIP, td=(t - px) / PIP, px=px)
    _tr[key] = res
    return res


_tg = {}


def targets(wtf, tau, s, ref_close):
    key = (wtf, tau, s)
    if key not in _tg: _tg[key] = chart_targets(wtf, tau, s, ref_close)
    return _tg[key]


def stop_of(q, form, t0):
    """mirrored (price*side) stop. Every signal stores raw prices."""
    s = q["s"]
    if form == "line": return s * q["line_stop"]
    close, ext = s * q["close"], s * q["ext"]
    return ext - 0.25 * (close - ext)


def run_one(q, X, form, t0):
    s = q["s"]; rawclose = q["close"]
    if X == "X1": tg = None
    else:
        v = targets(q["wtf"], q["tau"], s, rawclose)[0 if X == "X2" else 1]
        if v is None: return "notarget"
        tg = s * v
    r = trade(s, q["tau"], stop_of(q, form, t0), tg)
    return r if r else "passed"


def one_position(sigs, X, form, t0):
    got, skipped, open_until, stopped = [], dict(notarget=0, passed=0), -1, {1: None, -1: None}
    for q in sigs:
        s = q["s"]
        if int(np.searchsorted(MT, q["tau"])) <= open_until: continue
        if not t0 and stopped[s] is not None:
            x = VIEW[q["tf"], s]; jx = stopped[s]; i = q["i"]
            zone = x["s20"][jx+1:i+1] + NEAR20 * x["a"][jx+1:i+1]; low = x["l"][jx+1:i+1]
            away = np.flatnonzero(low > zone)
            if not (len(away) and (low[away[0]+1:] <= zone[away[0]+1:]).any()): continue
        r = run_one(q, X, form, t0)
        if isinstance(r, str): skipped[r] += 1; continue
        got.append((q, r)); open_until = r["k"]
        if not t0:
            stopped[s] = int(np.searchsorted(TF[q["tf"]]["start"], MT[r["k"]], side="right")) - 1 if r["how"] == "stop" else None
    return got, skipped


VIEW = {(tf, s): side_view(tf, s) for tf in TF for s in (1, -1)}


def bar_class(size, tf):
    """class of every timing-frame bar per side, for the random pool."""
    wtf = DEF_WTF[size]; end = TF[tf]["end"]; out = {}
    idxs = {w: np.searchsorted(B[w]["end"], end, side="right") - 1 for w in ("D", "H4", wtf)}
    d = {w: np.array([x["dir"] for x in ST[w]])[idxs[w]] for w in ("D", "H4")}
    for w in ("D", "H4"): d[w][idxs[w] < 0] = 9
    j = idxs[wtf]; turn = np.array([x[0] for x in TURN[wtf]])[j]; age = j - np.array([x[1] for x in TURN[wtf]])[j]
    for s in (1, -1):
        a = (d["D"] == s) & (d["H4"] == s); b = (d["D"] == 0) & (d["H4"] == s)
        c = ~a & ~b & (turn == s) & (age >= 0) & (age <= AGE) & (j >= 0)
        cls = np.full(len(end), "x"); cls[c] = "c"; cls[b] = "b"; cls[a] = "a"; out[s] = cls
    return out


def year_mask(end, y):
    a, b = YEARS[y]
    return (end >= np.datetime64(a)) & (end < np.datetime64(b))


class Pool:
    def __init__(self, size, tf, real, t0):
        """real = every real signal of this (size, timing frame): source of pullback length / wave frame / width."""
        self.size, self.tf, self.t0 = size, tf, t0
        self.b = B[tf]; self.cls = bar_class(size, tf)
        self.spec = [(q["L"], q["wtf"], (q["close"] - q["line_stop"]) * q["s"] / self.b["a"][q["i"]] if t0 else None) for q in real]
        self.bars, self.vals = {}, {}

    def members(self, s, y, cls):
        key = (s, y, cls)
        if key not in self.bars:
            rng = np.random.default_rng(zlib.crc32(repr((self.size, self.tf, self.t0, key)).encode()))
            end = self.b["end"]
            ok = np.flatnonzero((self.cls[s] == cls) & year_mask(end, y))
            ok = ok[ok >= 100]
            pick = rng.choice(ok, min(NPOOL, len(ok)), replace=False)
            self.bars[key] = [(int(i), self.spec[int(rng.integers(len(self.spec)))]) for i in pick]
        return self.bars[key]

    def values(self, s, y, cls, X, form):
        key = (s, y, cls, X, form)
        if key not in self.vals:
            out = []; b = self.b
            for i, (L, wtf, wid) in self.members(s, y, cls):
                close = b["c"][i]; ext = b["l"][i-L+1:i+1].min() if s > 0 else b["h"][i-L+1:i+1].max()
                q = dict(s=s, tau=b["end"][i], wtf=wtf, close=close, ext=ext)
                if form == "line":
                    k = int(np.searchsorted(MT, q["tau"]))
                    if k >= N: continue
                    q["line_stop"] = s * (M[s]["fill"][k] - wid * b["a"][i])
                r = run_one(q, X, form, self.t0)
                if not isinstance(r, str): out.append(r["pips"])
            self.vals[key] = np.array(out)
        return self.vals[key]


def stats(got, skipped, y, pool, X, form, days):
    g = [(q, r) for q, r in got if np.datetime64(YEARS[y][0]) <= q["tau"] < np.datetime64(YEARS[y][1])]
    p = np.array([r["pips"] for _, r in g]); n = len(p)
    seq = np.array([r["pips"] for _, r in sorted(g, key=lambda t: t[1]["k"])]); cum = np.r_[0, np.cumsum(seq)]
    w, l = p[p > 0], p[p <= 0]; aw = w.mean() if len(w) else 0; al = -l.mean() if len(l) else 0
    a, b = YEARS[y]
    d = dict(year=y, entries=n, wins=len(w), losses=len(l), win_pct=round(100 * len(w) / n, 1) if n else np.nan,
             breakeven_pct=round(100 * al / (aw + al), 1) if n and aw + al > 0 else np.nan,
             pips=round(float(p.sum())), yen=round(float(p.sum()) * 100), worst_pips=round(float(p.min())) if n else 0,
             maxdd_pips=round(float((np.maximum.accumulate(cum) - cum).max())),
             per_week=round(n / ((b - a).days / 7), 2), per_day=round(n / days[y], 3),
             stop_pips=round(float(np.mean([r["sd"] for _, r in g])), 1) if n else np.nan,
             target_pips=round(float(np.mean([r["td"] for _, r in g])), 1) if n else np.nan,
             open_at_end=sum(r["how"] == "end" for _, r in g))
    rng = np.random.default_rng(105)
    tot = np.zeros(DRAWS); wins = np.zeros(DRAWS); used = 0
    for q, r in g:
        v = pool.values(q["s"], y, q["cls"], X, form)
        if not len(v): continue
        pick = v[rng.integers(len(v), size=DRAWS)]; tot += pick; wins += pick > 0; used += 1
    d["rand_missing"] = n - used
    if used:
        d.update(rand_mean=round(float(tot.mean())), rand_p95=round(float(np.percentile(tot, 95))),
                 rand_p=round(float((tot >= p.sum() - 1e-9).mean()), 3), rand_win_pct=round(float(100 * wins.mean() / used), 1))
    return d


def main(size):
    S, T0_ = pickle.load(open(SCRATCH / "rs_sigs.pkl", "rb"))
    day = pd.Series(MT).dt.floor("D"); cnt = day.value_counts()
    days = {y: int(((cnt.index >= a) & (cnt.index < b) & (cnt > 600)).sum()) for y, (a, b) in YEARS.items()}
    rows, trades = [], []
    specs = []
    for P in ("P1", "P2", "P3"):
        if P != "P1":
            specs += [(P, "T0", T0_[size, P], "S1", True), (P, "T0L", T0_[size, P], "line", True)]
        specs += [(P, T, S[size, P, tf], "S1", False) for T, tf in (("T1", "H1"), ("T2", "M15"), ("T3", "M5"))]
    pools = {}
    for P, T, sigs, form, t0 in specs:
        tf = "M15" if t0 and size == "big" else "M5" if t0 else dict(T1="H1", T2="M15", T3="M5")[T]
        if (tf, t0) not in pools:
            real = T0_[size, "P2"] if t0 else [q for p in ("P1", "P2", "P3") for q in S[size, p, tf]]
            pools[tf, t0] = Pool(size, tf, real, t0)
        for X in ("X1", "X2", "X3"):
            got, sk = one_position(sigs, X, form, t0)
            meta = dict(size=size, place=P, timing=T, target=X, signals=len(sigs), no_target=sk["notarget"], passed_at_fill=sk["passed"])
            for y in (1, 2): rows.append(dict(meta, **stats(got, sk, y, pools[tf, t0], X, form, days)))
            trades += [dict(size=size, place=P, timing=T, target=X, side=q["s"], cls=q["cls"], line_frame=q["wtf"], signal_close=pd.Timestamp(q["tau"]),
                            fill=round(abs(r["px"]), 3), stop_pips=round(r["sd"], 1), target_pips=round(r["td"], 1), pips=round(r["pips"], 1),
                            exit=r["how"], exit_time=pd.Timestamp(MT[r["k"]])) for q, r in got]
            print(size, P, T, X, len(got), flush=True)
    pd.DataFrame(rows).to_csv(ME / f"tables/rows_{size}.csv", index=False)
    pd.DataFrame(trades).to_csv(ME / f"tables/trades_{size}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
