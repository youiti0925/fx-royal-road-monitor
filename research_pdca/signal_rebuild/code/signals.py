"""Entry lists for S0, S0m, S1..S4, S1p, S2p (../PREREG.md). No outcome is computed here. 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "research_pdca/broad_scenes/code")]
import broad                                              # noqa: E402  (read only)
from broad import np, pd, gen, reversal                   # noqa: E402

SIG = dict(BIG="M15", SMALL="M5")
SEED = 20261229
SIGNALS = ("S0", "S0m", "S1", "S2", "S3", "S4", "S1p", "S2p")


def prepare(m1, asof):
    return broad.prepare(m1, asof)


class Targets:
    """target 1 = nearest major level (broad.Ctx.major); target 2 = end of the whole-flow leg."""
    memo, window, major = broad.Ctx.memo, broad.Ctx.window, broad.Ctx.major

    def __init__(self, X, size, ttf):
        self.X, self.size, self.cache, self.ttf = X, size, {}, ttf
        self.c = broad.SIZES[size]; x = X[ttf]
        self.x, self.d = x, X[self.c["dtf"]]; self.xend = x.end.values
        m1 = X["m1"]; self.mt, self.bc, self.ac = m1.t.values, m1.BidClose.values, m1.AskClose.values

    def t2_start(self, b, sg):
        def f():
            d = self.d
            a0 = int(np.searchsorted(self.xend, np.datetime64(d.t.iat[b] - broad.JST), "right"))
            z = int(np.searchsorted(self.xend, np.datetime64(d.end.iat[b]), "right"))
            v = (self.x.l if sg > 0 else self.x.h).values[a0:max(z, a0 + 1)]
            return a0 + int(np.argmin(sg * v))
        return self.memo(("s0", b, sg), f)

    def __call__(self, i, sg, nd, pbi):
        """-> (t1, t2) known at the close of bar i; nan = none."""
        j = int(np.searchsorted(self.mt, self.xend[i])) - 1
        price = float(max(self.ac[j], self.bc[j] + .004) if sg > 0 else self.bc[j])
        t1, _ = self.major(self.c["dtf"], nd, sg, price, self.c["near"], self.c["far"])
        org = int(self.X["dir"][self.c["dtf"]]["origin"][nd - 1])
        s0 = self.t2_start(org, sg); t2 = np.nan
        if s0 < pbi:
            x = self.x; S = float((x.l if sg > 0 else x.h).values[s0]); seg = (x.h if sg > 0 else x.l).values[s0:pbi + 1]
            F = float(seg.max() if sg > 0 else seg.min())
            if sg * (F - S) > 0: t2 = F
        return (np.nan if t1 is None else float(t1)), t2


def episodes(X, size):
    """per signal-tf bar: episode id (-1 = none), side, armed, Ei, pullback extreme price and bar (incl. this bar), nd."""
    c_ = broad.SIZES[size]; ttf = SIG[size]; x = X[ttf]; h, l = x.h.values, x.l.values; n = len(x)
    nd = np.searchsorted(X["end"][c_["dtf"]], X["end"][ttf], "right")
    state, A = X["dir"][c_["dtf"]]["state"], X["atr"][c_["dtf"]]
    ep = np.full(n, -1); side = np.zeros(n, int); armed = np.zeros(n, bool); Ei = np.zeros(n, int); pb = np.full(n, np.nan); pbi = np.zeros(n, int)
    last, k, E, ei, p, pi, arm = 0, -1, 0., 0, None, 0, False
    for i in range(n):
        sg = int(state[nd[i] - 1]) if nd[i] >= 15 else 0
        if sg == 0: last = 0; continue
        fav, adv = (h[i], l[i]) if sg > 0 else (l[i], h[i])
        if sg != last or sg * (fav - E) > 0:
            last, E, ei, p, arm = sg, fav, i, None, False; k += 1
        else:
            if p is None or sg * (adv - p) < 0: p, pi = adv, i
            arm = arm or sg * (E - p) >= A[nd[i] - 1]
            pb[i], pbi[i] = p, pi
        ep[i], side[i], armed[i], Ei[i] = k, sg, arm, ei
    return dict(ep=ep, side=side, armed=armed, Ei=Ei, pb=pb, pbi=pbi, nd=nd)


def pivots(x, a):
    """confirmed zigzag pivots known at the close of each bar (last 4)."""
    out = []
    for P in reversal({"h": x.h.values, "l": x.l.values, "a": a}, 2.0):
        out.append(tuple((p[0], int(p[1]), float(p[2])) for p in P[-4:]))
    return out


def candle(o, h, l, c, i, sg):
    """'engulf' / 'pin' / '' for side sg at bar i."""
    body = sg * (c[i] - o[i])
    if body <= 0: return ""
    if sg * (c[i-1] - o[i-1]) < 0 and sg * (o[i] - c[i-1]) <= 1e-9 and sg * (c[i] - o[i-1]) >= -1e-9: return "engulf"
    low = min(o[i], c[i]) - l[i]; up = h[i] - max(o[i], c[i])
    wick, other = (low, up) if sg > 0 else (up, low)
    return "pin" if wick >= 2 * body - 1e-9 and wick > other else ""


def patterns(X, size, ep):
    """neck breaks. -> [dict(kind, i (break bar), j (signal bar), plain, neck, end, pts)]"""
    ttf = SIG[size]; x = X[ttf]; o, h, l, c = (x[k].values for k in "ohlc"); A = X["atr"][ttf]; n = len(x)
    P = pivots(x, A); out = []; done = set(); cur = None
    S = {1: (l, h, c, o), -1: (-h, -l, -c, -o)}                    # sell = mirrored series
    for i in range(20, n - 1):
        if not ep["armed"][i] or len(P[i-1]) < 2: continue
        sg = int(ep["side"][i]); lo, hi, cl, op = S[sg]; e = ep["ep"][i]; ei = ep["Ei"][i]; a = A[i]
        if cl[i] <= op[i]: continue
        q = P[i-1]; want = "H" if sg > 0 else "L"
        k = len(q) - 1
        if q[k][0] != want: k -= 1
        if k < 1: continue
        N = q[k]; L1 = q[k-1]; neck = sg * N[2]; iN = N[1]
        if iN >= i or L1[1] <= ei: continue
        i2 = iN + 1 + int(np.argmin(lo[iN+1:i+1])); v2 = lo[i2]; v1 = sg * L1[2]; pbs = sg * ep["pb"][i]
        shapes = []
        if abs(v2 - v1) <= .5 * a and min(v1, v2) <= pbs + .5 * a:
            shapes.append(("double", neck, min(v1, v2), [("L1", L1[1], v1), ("neck", iN, neck), ("L2", i2, v2)]))
        if k >= 3:
            LS, N1 = q[k-3], q[k-2]; vs, n1 = sg * LS[2], sg * N1[2]
            if (LS[1] > ei and v1 < min(vs, v2) - .5 * a and abs(vs - v2) <= 1.0 * a and abs(n1 - neck) <= 1.0 * a and v1 <= pbs + .5 * a):
                shapes.append(("ihs", max(n1, neck), v2, [("LS", LS[1], vs), ("N1", N1[1], n1), ("head", L1[1], v1), ("N2", iN, neck), ("RS", i2, v2)]))
        for kind, level, end, pts in shapes:
            for plain in (False, True):
                thr = level if plain else level + .3 * a
                if not (cl[i] >= thr and (cl[i] > level) and (cl[iN+1:i] < (level + 1e-9 if plain else level + .3 * a)).all()): continue
                j = i
                if not plain:
                    j = i + 1
                    if not (cl[j] > cl[i] and ep["ep"][j] == e): continue
                if (plain, e, j) in done: continue
                done.add((plain, e, j))
                out.append(dict(kind=kind, i=i, j=j, plain=plain, sg=sg, ep=int(e), neck=sg * level, end=sg * end, pts=[(nm, b, sg * v) for nm, b, v in pts]))
    return out


def retests(X, size, ep, b):
    """-> (S2 bar or None, S4 bar or None, S4 candle)"""
    ttf = SIG[size]; x = X[ttf]; o, h, l, c = (x[k].values for k in "ohlc"); A = X["atr"][ttf]; sg, j = b["sg"], b["j"]
    adv = l if sg > 0 else h; neck = b["neck"]; touched = False; s2 = s4 = None; name = ""
    for k in range(j + 1, min(j + 49, len(x))):
        a = A[k]
        if ep["ep"][k] != b["ep"] or sg * (adv[k] - neck) < -1.0 * a or sg * (adv[k] - (b["end"] - sg * .5 * a)) <= 0: break
        touched = touched or sg * (adv[k] - neck) <= .3 * a
        if not (touched and sg * (c[k] - o[k]) > 0 and sg * (c[k] - neck) > 0): continue
        if s2 is None: s2 = k
        cd = candle(o, h, l, c, k, sg)
        if cd and min(sg * (adv[k] - neck), sg * (adv[k-1] - neck)) <= .3 * a:
            s4, name = k, cd; break
    return s2, s4, name


def detect(X, size, tail=None):
    """-> (entries {signal: [dict]}, episodes, targets function for the signal tf)."""
    ttf = SIG[size]; x = X[ttf]; o, h, l, c = (x[k].values for k in "ohlc"); A = X["atr"][ttf]
    ep = episodes(X, size); T = Targets(X, size, ttf)
    E = {s: [] for s in SIGNALS}

    def add(sig, j, sg, end, e, **k):
        nd = int(ep["nd"][j]); pbi = int(ep["pbi"][j])
        t1, t2 = T(j, sg, nd, pbi) if tail is None or j >= len(x) - tail else (np.nan, np.nan)
        E[sig].append(dict(size=size, signal=sig, tf=ttf, j=int(j), time_utc=x.end.iat[j], sg=sg, ep=int(e), end=float(end),
                           stop=float(end - sg * .5 * A[j]), t1=t1, t2=t2, **k))
    for b in patterns(X, size, ep):
        s2, s4, name = retests(X, size, ep, b)
        meta = dict(kind=b["kind"], neck=b["neck"], brk=b["i"], conf=b["j"], pts=b["pts"])
        suf = "p" if b["plain"] else ""
        add("S1" + suf, b["j"], b["sg"], b["end"], b["ep"], **meta)
        if s2 is not None: add("S2" + suf, s2, b["sg"], b["end"], b["ep"], **meta)
        if s4 is not None and not b["plain"]: add("S4", s4, b["sg"], b["end"], b["ep"], candle=name, **meta)
    for s in E:                                            # two breaks can share one retest bar: one entry per bar
        seen = set(); E[s] = [r for r in sorted(E[s], key=lambda r: r["j"]) if not (r["j"] in seen or seen.add(r["j"]))]
    prev = {}
    for i in np.flatnonzero(ep["armed"]):
        sg = int(ep["side"][i]); e = ep["ep"][i]; adv = l if sg > 0 else h; pb = ep["pb"][i]
        cd = candle(o, h, l, c, i, sg)
        if not cd: continue
        low = adv[i] if cd == "pin" else (min(adv[i], adv[i-1]) if sg > 0 else max(adv[i], adv[i-1]))
        if sg * (low - pb) > 1e-9 or (cd == "engulf" and ep["ep"][i-1] != e) or (e in prev and sg * (low - prev[e]) >= 0): continue
        prev[e] = low
        add("S3", i, sg, low, e, candle=cd)
    # ---- S0 (broad_scenes, its own bars) and S0m (same rule on the signal tf)
    keep = broad.SIZES[size]["ttf"]
    for sig, tf in (("S0", keep), ("S0m", ttf)):
        broad.SIZES[size]["ttf"] = tf
        try: _, sc = broad.scan(X, size)
        finally: broad.SIZES[size]["ttf"] = keep
        y = X[tf]; Ty = Targets(X, size, tf); Ay = X["atr"][tf]
        for s in sc:
            i, sg = s["i"], s["sg"]
            t1, t2 = Ty(i, sg, s["nd"], s["pbi"]) if tail is None or i >= len(y) - tail else (np.nan, np.nan)
            # the signal-tf episode that holds the pullback extreme (for the random baseline)
            a0 = int(np.searchsorted(x.end.values, np.datetime64(y.end.iat[s["pbi"]]), "right")) - 1
            a1 = max(0, int(np.searchsorted(x.end.values, np.datetime64(y.end.iat[s["pbi"] - 1]), "right"))) if s["pbi"] else 0
            seg = (x.l if sg > 0 else -x.h).values[a1:a0 + 1]; k = a1 + int(np.argmin(seg))
            E[sig].append(dict(size=size, signal=sig, tf=tf, j=int(i), time_utc=y.end.iat[i], sg=sg,
                               ep=int(ep["ep"][k]) if ep["side"][k] == sg else -1, end=s["pb"], stop=float(s["pb"] - sg * .5 * Ay[i]), t1=t1, t2=t2))
    return E, ep, T
