"""Triggers, scene4 places and chart targets (rules: ../PREREG.md). Everything here uses closed bars only; no outcomes."""
from types import SimpleNamespace
from base import *

B = all_bars()
STB = {tf: wave_states(B[tf], "V2") for tf in ("D", "H4", "H1", "M15")}
ST = {tf: STB[tf][0] for tf in STB}
HIGH_ORDER = dict(D=0, H4=1, H1=0, M15=1)
DEF_WTF = dict(big="H4", small="H1")


def idx(tf, when):
    """last bar of tf closed at or before `when`."""
    return int(np.searchsorted(B[tf]["end"], when, side="right") - 1)


def turns(b):
    """copy of scene4 features.turns (K13/K14)."""
    c = b["c"]; W = Waves(b); key = {1: None, -1: None}; used = set(); turn, tb, out = 0, -1, []
    for i in range(len(c)):
        W.step(i)
        H = [x for x in W.big if x[0] == "H"][-2:]; L = [x for x in W.big if x[0] == "L"][-2:]
        if len(H) == 2 and len(L) == 2:
            if H[1][2] > H[0][2] and L[1][2] > L[0][2]:
                if L[1][1] not in used: key[-1] = (L[1][1], L[1][2])
                if turn == -1 and L[1][1] > tb: turn = 0
            elif H[1][2] < H[0][2] and L[1][2] < L[0][2]:
                if H[1][1] not in used: key[1] = (H[1][1], H[1][2])
                if turn == 1 and H[1][1] > tb: turn = 0
        for s in (-1, 1):
            if key[s] and (c[i] - key[s][1]) * s > 0:
                turn, tb = s, i; used.add(key[s][0]); key[s] = None
        out.append((turn, tb))
    return out


TURN = {tf: turns(B[tf]) for tf in ST}


def dirs(when):
    out = {}
    for tf in ("D", "H4"):
        i = idx(tf, when); out[tf] = ST[tf][i]["dir"] if i >= 0 else 9
    return out


def klass(when, d, broken, wtf, t):
    """scene4 features.klass: a / b / c / x."""
    q = dirs(when)
    if q["D"] == d and q["H4"] == d: return "a"
    if q["D"] == 0 and q["H4"] == d: return "b"
    turn, tb = TURN[wtf][t]
    if broken and turn == d and 0 <= t - tb <= AGE: return "c"
    return "x"


def zone50(wtf, t, d, L):
    """scene4 g3 fib: line inside 50..61.8% of the push, +-0.5 wave ATR."""
    s = ST[wtf][t]
    if not (s["dir"] == d and np.isfinite(s["S"]) and (s["E"] - s["S"]) * d > 0): return False
    a, b = (s["E"] - f * (s["E"] - s["S"]) for f in (.5, .618)); m = MARGIN * B[wtf]["a"][t]
    return bool(min(a, b) - m <= L <= max(a, b) + m)


# ---------------- scene4 places ----------------
_cache = {}


def load_scenes(wtf):
    return pickle.load(open(SCRATCH / f"rs_{wtf}.pkl", "rb"))


def touches(wtf):
    """line reaches from scene4 scenes (incl. broken-line retests and flips)."""
    wb, rb = B[wtf], B[RT[wtf]]; out = []
    for p in load_scenes(wtf):
        items = [(p["r"], p["d"], p["mirror"], p["t"], p["r"])]     # (touch bar, dir, broken, wave bar, bar at which it is known)
        if p["out"] == "flip":
            e, d = p["entry"], p["edir"]; j = e
            while j > p["r"] and ((rb["h"][j-1] >= p["L"] - p["tol"]) if d == -1 else (rb["l"][j-1] <= p["L"] + p["tol"])): j -= 1
            items.append((j, d, True, idx(wtf, rb["start"][e]), e))
        for r, d, broken, t, known in items:
            hs = history(wb, p["q"], t, _cache.setdefault(wtf, {}))
            if hs["bounce"] + hs["flip"] < 1: continue
            L = price_at(p["q"], t)
            out.append(dict(wtf=wtf, start=rb["start"][r], end=rb["end"][known], d=d, broken=broken, t=t, L=L, q=p["q"],
                            zone=zone50(wtf, t, d, L), strength=hs["strength"], hist=hs))
    return sorted(out, key=lambda x: x["end"])


# ---------------- 20 SMA trigger (sma_1h reading G without 75 SMA direction) ----------------
K, RUN, BACK, NEAR20 = 2.3, 19, 18, 0.25
TF = {}
for tf in ("H1", "M15", "M5"):
    b = B[tf]; c = pd.Series(b["c"])
    TF[tf] = dict(b, s20=c.rolling(20).mean().values, s75=c.rolling(75).mean().values)


def side_view(tf, s):
    b = TF[tf]; m = own.mirror(dict(o=b["o"], h=b["h"], l=b["l"], c=b["c"]), s)
    return dict(m, s20=s * b["s20"], s75=s * b["s75"], a=b["a"])


def triggers(tf):
    out = []
    for s in (1, -1):
        x = side_view(tf, s); n = len(x["c"]); s20, c, o, l, a = x["s20"], x["c"], x["o"], x["l"], x["a"]
        up = c > s20
        rl = np.zeros(n, int)
        for i in range(1, n): rl[i] = rl[i-1] + 1 if up[i] else 0
        leg = (rl >= RUN) & np.r_[np.zeros(18, bool), s20[18:] > s20[:-18]]
        side = pd.Series(c > x["s75"])
        calm = (side != side.shift()).astype(float).rolling(35).sum().values <= 2
        touch = l <= s20 + NEAR20 * a
        med = pd.Series(np.abs(c - o)).rolling(20).median().shift(1).values
        last, prev = -999, -1
        for i in range(100, n):
            if leg[i-1]: last = i - 1
            if i - last > BACK or not calm[i]: continue
            body = c[i] - o[i]
            if not (body > 0 and body >= K * med[i] and c[i] > s20[i] and l[i] <= s20[i] + NEAR20 * a[i]): continue
            t = [j for j in range(max(last, prev) + 1, i + 1) if touch[j]]
            if not t: continue
            prev = i
            end = TF[tf]["end"][i]
            if not (np.datetime64("2022-02-11") <= end < np.datetime64("2024-02-01")): continue
            out.append(dict(s=s, i=i, e=last, prev=t[0], tau=end, ext=s * l[last+1:i+1].min(), L=i - last,
                            close=s * c[i], touch=t))
    return sorted(out, key=lambda q: (q["tau"], q["s"]))


def qualify(g, tch, tf, size, zone):
    """best scene4 line reached during this pullback, with class a/b/c. tch: dict wtf -> (ends, list)."""
    s, tau = g["s"], g["tau"]; t0 = TF[tf]["end"][g["e"]]; best = None
    for wtf in SIZES[size]:
        ends, lst = tch[wtf]
        for k in range(np.searchsorted(ends, t0, side="right"), np.searchsorted(ends, tau, side="right")):
            x = lst[k]
            if x["d"] != s or x["start"] < t0 or (g["close"] - x["L"]) * s <= 0 or (zone and not x["zone"]): continue
            cls = klass(tau, s, x["broken"], wtf, x["t"])
            if cls == "x": continue
            key = (HIGH_ORDER[wtf], -x["strength"])
            if best is None or key < best[0]: best = (key, dict(x, cls=cls))
    return best[1] if best else None


def signal(size, tf, g, place, P):
    """one entry candidate, timing T1..T3."""
    s, tau = g["s"], g["tau"]
    if P == "P1":
        wtf = DEF_WTF[size]; cls = klass(tau, s, False, wtf, idx(wtf, tau))
        if cls == "x": return None
        line = None
    else:
        wtf, cls, line = place["wtf"], place["cls"], place
    return dict(size=size, tf=tf, P=P, s=s, i=g["i"], e=g["e"], tau=tau, L=g["L"], ext=g["ext"], close=g["close"], wtf=wtf, cls=cls, line=line,
                touch=g["touch"])


def signals_t123(tch):
    out = {}
    for tf in ("H1", "M15", "M5"):
        G = triggers(tf)
        for size in SIZES:
            for P in ("P1", "P2", "P3"):
                L = []
                for g in G:
                    place = None if P == "P1" else qualify(g, tch, tf, size, P == "P3")
                    if P != "P1" and place is None: continue
                    q = signal(size, tf, g, place, P)
                    if q: L.append(q)
                out[size, P, tf] = L
    return out


def touch_index():
    out = {}
    for w in ("D", "H4", "H1", "M15"):
        L = touches(w); out[w] = (np.array([x["end"] for x in L]), L)
    return out


# ---------------- T0: scene4's own trigger ----------------
def signals_t0():
    out = {}
    for size, wtfs in SIZES.items():
        L2 = []; L3 = []
        for wtf in wtfs:
            wb, rb = B[wtf], B[RT[wtf]]
            for p in entries(load_scenes(wtf), wb, rb):
                e, d = p["entry"], p["edir"]; t = idx(wtf, rb["start"][e]); tau = rb["end"][e]
                if not (np.datetime64("2022-02-11") <= tau < np.datetime64("2024-02-01")): continue
                broken = p["mirror"] or p["out"] == "flip"
                cls = klass(rb["start"][e], d, broken, wtf, p["t"])
                if cls == "x": continue
                hs = history(wb, p["q"], t, _cache.setdefault(wtf, {}))
                if hs["bounce"] + hs["flip"] < 1: continue
                Lp = price_at(p["q"], t); r = p["r"]
                if p["out"] == "flip":
                    r = e
                    while r > p["r"] and ((rb["h"][r-1] >= p["L"] - p["tol"]) if d == -1 else (rb["l"][r-1] <= p["L"] + p["tol"])): r -= 1
                ext = rb["l"][r:e+1].min() if d == 1 else rb["h"][r:e+1].max()
                q = dict(size=size, tf=RT[wtf], P="P2", s=d, i=e, e=r - 1, tau=tau, L=e - r + 1, ext=ext, close=rb["c"][e], wtf=wtf, cls=cls,
                         line=dict(L=Lp, q=p["q"], t=t), line_stop=Lp - d * MARGIN * wb["a"][t])
                L2.append(q)
                if zone50(wtf, t, d, Lp): L3.append(dict(q, P="P3"))
        for P, L in (("P2", L2), ("P3", L3)):
            out[size, P] = sorted(L, key=lambda q: (q["tau"], HIGH_ORDER[q["wtf"]]))
    return out


# ---------------- targets ----------------
_snap = {}


def snap(wtf):
    """per wave bar: number of raw swings known, big turns inside the window."""
    if wtf not in _snap:
        W = Waves(B[wtf]); n_, big = [], []
        for i in range(len(B[wtf]["c"])):
            W.step(i); n_.append(len(W.raw)); big.append(tuple(tuple(v) for v in W.big if v[1] >= i - LOOK))
        _snap[wtf] = (W.raw, n_, big)
    return _snap[wtf]


_sl = {}


def x2(wtf, t, d, ref, tol):
    """nearest line with bounce history beyond ref (horizontal or slanted), known at wave bar t."""
    wb = B[wtf]; a = wb["a"][t]
    if not np.isfinite(a): return None
    raw, n_, big = snap(wtf); raw = raw[:n_[t]]; a0 = max(0, t - LOOK)
    if (wtf, t) not in _sl:
        _sl[wtf, t] = slant_defs(wb, SimpleNamespace(big=list(big[t]), raw=raw), t)
    cands = []
    for v in list(big[t]) + [v for v in raw[-400:] if v[1] >= a0]:
        if v[1] >= a0 and v[3] <= t and abs(v[2] - ref) <= NEAR * a and (v[2] - ref) * d > tol:
            cands.append((abs(v[2] - ref), v[2], dict(kind="flat", price=float(v[2]))))
    for q in _sl[wtf, t]:
        v = price_at(q, t)
        if abs(v - ref) <= NEAR * a and (v - ref) * d > tol: cands.append((abs(v - ref), v, q))
    for _, v, q in sorted(cands, key=lambda c: c[0]):
        hs = history(wb, q, t, _cache.setdefault(wtf, {}))
        if hs["bounce"] + hs["flip"] >= 1: return float(v)
    return None


def chart_targets(wtf, tau, d, ref):
    """(X2, X3) prices or None."""
    t = idx(wtf, tau); j = idx(RT[wtf], tau)
    if t < 0 or j < 1: return None, None
    tol = TOLK * B[RT[wtf]]["a"][j]
    s = ST[wtf][t]
    if s["dir"] == d and np.isfinite(s["S"]) and (s["E"] - s["S"]) * d > 0:
        ext = s["E"]
    else:
        rb = B[RT[wtf]]; ext = (rb["h"] if d == 1 else rb["l"])[max(0, j - 200):j]
        ext = ext.max() if d == 1 else ext.min()
    return x2(wtf, t, d, ref, tol), (float(ext) if (ext - ref) * d > 0 else None)


def stop_s1(g):
    return g["ext"] - 0.25 * (g["close"] - g["ext"])
