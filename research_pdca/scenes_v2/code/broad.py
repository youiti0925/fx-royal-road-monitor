"""scenes_v2 (copy of broad_scenes/code/broad.py; broad_scenes is untouched). Two computation fixes, direction rule unchanged:
  1) pullback extreme = deepest price against the side since the end (latest extreme) of the whole-flow leg -> leg_pullback()
  2) target 1 = nearest confirmed swing high (buy) / low (sell), 5 bars each side, on H1 / H4 / D -> swing_targets()
The scene list (which bar is a scene) is NOT changed: scan() is the old one.

python -B broad.py BIG|SMALL            build tables/scenes_<size>.csv and funnel_<size>.csv
python -B broad.py BIG|SMALL --cut      recompute 20 random scenes with all later minutes removed
実験. Facts only (../PREREG.md). NO outcome, NO win rate, NO result is computed."""
import sys
from bisect import bisect_left, bisect_right
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(ROOT / "research_pdca/zone_scenes/code"), str(ROOT / "research_pdca/sheet20/code"), str(ROOT / "scripts")]
import conditions_gate                                   # noqa: E402
import find                                              # noqa: E402  (zone_scenes, read only: bands)
import gen, dow                                          # noqa: E402  (sheet20 / zone_scenes, read only)
from gen import np, pd, JST, own, reversal               # noqa: E402

H = pd.Timedelta
SIZES = dict(BIG=dict(dtf="H4", ttf="H1", near="35D", far="182D"), SMALL=dict(dtf="H1", ttf="M15", near="7D", far="35D"))
SEED = 20261229


# ---------------- bars ----------------
def prepare(m1, asof):
    F = gen.frames(m1)
    b = own.bars(m1, "M15")
    F["M15"] = pd.DataFrame(dict(t=pd.DatetimeIndex(b["start"]) + JST, end=pd.DatetimeIndex(b["end"]), **{k: b[k] for k in "ohlc"}))
    X = {k: F[k][F[k].end <= asof].reset_index(drop=True) for k in ("H4", "H1", "M15", "M5")}
    D, W = gen.daily_weekly(X["H1"])
    D["end"] = D.t + H("22h"); W["end"] = W.t + H("4D22h")
    X["D"] = D[D.end <= asof].reset_index(drop=True); X["W"] = W[W.end <= asof].reset_index(drop=True)
    X["atr"] = {k: gen.atr(X[k]) for k in ("H4", "H1", "M15", "M5", "D")}
    X["dir"] = {k: dow.direction(X[k]) for k in ("W", "D", "H4", "H1")}
    X["end"] = {k: X[k].end.values for k in ("W", "D", "H4", "H1", "M15", "M5")}
    X["m1"] = m1
    return X


def pivot_history(x, a, k=2.0):
    """zigzag as known at each bar: tuple of the last 4 low / high pivot bars."""
    out = {1: [], -1: []}
    for P in reversal({"h": x.h.values, "l": x.l.values, "a": a}, k):
        for sg, s in ((1, "L"), (-1, "H")):
            q = []
            for p in reversed(P):
                if p[0] == s:
                    q.append(int(p[1]))
                    if len(q) == 4: break
            out[sg].append(q)
    return out


def doubles(x, a):
    """sheet20 rule shapes (zigzag 2 x ATR on M5, two ends within 0.5 ATR): every candidate with the bar at which it became known."""
    out = {1: [], -1: []}; seen = set()
    for t, P in enumerate(reversal({"h": x.h.values, "l": x.l.values, "a": a}, 2.0)):
        if len(P) < 3: continue
        typ, i2, p2 = P[-1][0], int(P[-1][1]), float(P[-1][2]); i1, p1 = int(P[-3][1]), float(P[-3][2])
        if (typ, i1, i2) in seen or not abs(p1 - p2) <= .5 * a[i2]: continue
        seen.add((typ, i1, i2))
        out[1 if typ == "L" else -1].append(dict(known=t, i1=i1, p1=p1, iN=int(P[-2][1]), neck=float(P[-2][2]), i2=i2, p2=p2))
    return out


def fastbands(x, width, k=2):
    """same grouping as gen.levels (densest first), only faster. -> [dict(lo, hi, n)]"""
    h, l = x.h.values, x.l.values; P = []
    if len(x) < 2 * k + 1: return []
    for i in range(k, len(x) - k):
        if h[i] >= h[i-k:i+k+1].max(): P.append((h[i], i, "H"))
        if l[i] <= l[i-k:i+k+1].min(): P.append((l[i], i, "L"))
    P.sort(); pr = [p[0] for p in P]; alive = [True] * len(P); out = []

    def key(a):
        g = [b for b in range(a, bisect_right(pr, pr[a] + width + 1e-9)) if alive[b]]
        kept = []
        for bar in sorted(P[b][1] for b in g):
            if not kept or bar - kept[-1] >= 4: kept.append(bar)
        return (len(kept), len(g), -pr[a]), g
    K = {a: key(a) for a in range(len(P))}
    while K:
        a = max(K, key=lambda q: (K[q][0], -q))
        (n, _, _), g = K[a]
        out.append(dict(lo=float(pr[g[0]]), hi=float(pr[g[-1]]), n=n))
        for b in g: alive[b] = False; K.pop(b, None)
        lo, hi = pr[g[0]] - width - 1e-9, pr[g[-1]]
        for q in list(K):
            if lo <= pr[q] <= hi: K[q] = key(q)
    return sorted(out, key=lambda q: q["lo"])


def swing_prices(x, k):
    h, l = x.h.values, x.l.values; out = []
    for j in range(k, len(x) - k):
        if h[j] >= h[j-k:j+k+1].max(): out.append(float(h[j]))
        if l[j] <= l[j-k:j+k+1].min(): out.append(float(l[j]))
    return out


# ---------------- scenes ----------------
def scan(X, size):
    c_ = SIZES[size]; x = X[c_["ttf"]]; o, h, l, c = (x[k].values for k in "ohlc")
    nd_all = np.searchsorted(X["end"][c_["dtf"]], X["end"][c_["ttf"]], "right")
    state, A_ = X["dir"][c_["dtf"]]["state"], X["atr"][c_["dtf"]]
    fun = dict(trigger_bars=len(x), with_direction=0, after_counter_move_bars=0, scenes=0); out = []
    last, E, Ei, pb, pbi = 0, 0.0, -1, None, -1
    for i in range(1, len(x)):
        nd = int(nd_all[i])
        sg = int(state[nd - 1]) if nd >= 15 else 0
        if sg == 0: last = 0; continue
        fun["with_direction"] += 1
        fav, adv = (h, l) if sg > 0 else (l, h)
        if sg != last: last, E, Ei, pb = sg, fav[i], i, None; continue
        A = A_[nd - 1]
        worse = pb is None or sg * (adv[i] - pb) < 0
        cp, cpi = (adv[i], i) if worse else (pb, pbi)
        armed = sg * (E - cp) >= A
        fun["after_counter_move_bars"] += bool(armed)
        if armed and sg * (c[i] - o[i]) > 0 and sg * (c[i] - fav[i-1]) > 0:
            out.append(dict(i=i, sg=sg, nd=nd, A=float(A), E=float(E), Ei=Ei, pb=float(cp), pbi=cpi))
            fun["scenes"] += 1; E, Ei, pb = fav[i], i, None
        elif sg * (fav[i] - E) > 0: E, Ei, pb = fav[i], i, None
        else: pb, pbi = cp, cpi
    return fun, out


# ---------------- fix 1: pullback point ----------------
def m1_jst(X, j):
    return X["m1"].t.iat[j] + pd.Timedelta("9h")


def extreme_bar(X, size, b, sg):
    """trigger-tf bar holding the low (buy) / high (sell) of direction bar b."""
    d, x = X[SIZES[size]["dtf"]], X[SIZES[size]["ttf"]]
    a0 = int(np.searchsorted(x.end.values, np.datetime64(d.t.iat[b] - JST), "right"))
    z = int(np.searchsorted(x.end.values, np.datetime64(d.end.iat[b]), "right"))
    v = (x.l if sg > 0 else x.h).values[a0:max(z, a0 + 1)]
    return a0 + int(np.argmin(sg * v))


def leg_pullback(X, size, s):
    """whole-flow leg = from the flow origin to its latest extreme F made before the trigger bar (1-minute order, bid).
    pullback extreme = deepest price against the side AFTER the minute that made F, up to the decision time.
    -> dict(S, E=F, Ei, pb, pbi, pbm = minute of pb), or None if there is no such leg (then the old point is kept)."""
    x, m = X[SIZES[size]["ttf"]], X["m1"]; i, sg, nd = s["i"], s["sg"], s["nd"]
    s0 = extreme_bar(X, size, int(X["dir"][SIZES[size]["dtf"]]["origin"][nd - 1]), sg)
    if s0 > i - 1: return None
    t = m.t.values; cut = lambda b: int(np.searchsorted(t, x.end.values[b], "left"))   # first minute after trigger-tf bar b
    a = cut(s0 - 1) if s0 else 0
    z, z1, nm = cut(s0), cut(i - 1), cut(i)
    fc, ac = ("BidHigh", "BidLow") if sg > 0 else ("BidLow", "BidHigh")
    mS = a + int(np.argmin(sg * m[ac].values[a:z]))                                    # minute of the leg start
    mf = m[fc].values[mS + 1:z1]
    if not len(mf): return None
    k = mS + 1 + len(mf) - 1 - int(np.argmax((sg * mf)[::-1]))                         # latest minute at the leg extreme
    F = float(mf[k - mS - 1]); S = float((x.l if sg > 0 else x.h).iat[s0])
    if sg * (F - S) <= 0: return None
    adv = m[ac].values[k + 1:nm]
    j = k + 1 + int(np.argmin(sg * adv))
    bar = lambda q: int(np.searchsorted(x.end.values, t[q], "right"))
    return dict(S=S, E=F, Ei=bar(k), pb=float(adv[j - k - 1]), pbi=bar(j), pbm=j)


# ---------------- fix 2: target ----------------
def swing_targets(C, n, sg, price):
    """confirmed swing highs (buy) / lows (sell), 5 bars each side (dow.pivots), H1 / H4 / D, beyond the price.
    -> [(price, {tf: bar index of the latest such swing})] nearest first. No distance filter, no band fallback."""
    out = {}
    for tf in ("H1", "H4", "D"):
        def sw(tf=tf):
            y = C.X[tf].iloc[:n[tf]]; T_, L_ = dow.pivots(y); j = sorted(T_ if sg > 0 else L_)
            return [(round(float((y.h if sg > 0 else y.l).iat[q]), 3), q) for q in j]
        for v, q in C.memo(("tgt", tf, n[tf], sg), sw):
            if sg * (v - price) > 0: out.setdefault(v, {})[tf] = q
    return sorted(out.items(), key=lambda kv: sg * kv[0])


# ---------------- facts ----------------
class Ctx:
    def __init__(self, X, size):
        self.X, self.size, self.c = X, size, SIZES[size]
        self.piv = pivot_history(X[self.c["dtf"]], X["atr"][self.c["dtf"]])
        self.dbl = doubles(X["M5"], X["atr"]["M5"])
        self.ind = {k: (gen.macd_rsi(X[k].c), X[k].c.rolling(20).mean().values, X[k].c.rolling(75).mean().values) for k in ("H1", "H4")}
        self.cal = CAL; self.yl = YL; self.cache = {}

    def memo(self, key, fn):
        if key not in self.cache: self.cache[key] = fn()
        return self.cache[key]

    def window(self, tf, n, days):
        x = self.X[tf]
        a = int(np.searchsorted(x.end.values, np.datetime64(x.end.iloc[n - 1] - H(days)), "right"))
        return x.iloc[a:n].reset_index(drop=True), a

    def major(self, tf, n, sg, price, near, far):
        """nearest 3+ band ahead with a swing of the next higher timeframe inside; near window, else far, else the nearest such swing."""
        up = {"H4": "D", "H1": "H4"}[tf]; X = self.X
        nu = int(np.searchsorted(X["end"][up], X["end"][tf][n - 1], "right"))
        sw = self.memo(("sw", up, nu), lambda: sorted(swing_prices(X[up].iloc[:nu], 3)))
        edge = lambda q: q["lo"] if sg > 0 else q["hi"]
        for days, label in ((near, "near band"), (far, "far band")):
            bands = self.memo(("lv", tf, n, days), lambda: fastbands(self.window(tf, n, days)[0], .25 * X["atr"][tf][n - 1]))
            c = [q for q in bands if q["n"] >= 3 and sg * (edge(q) - price) > 0 and bisect_left(sw, q["lo"] - 1e-9) < bisect_right(sw, q["hi"] + 1e-9)]
            if c:
                return min((edge(q) for q in c), key=lambda v: sg * v), f"{tf} {label} + {up} swing"
        c = [v for v in sw if sg * (v - price) > 0]
        return (min(c, key=lambda v: sg * v), f"{up} swing") if c else (None, "")


def rel(d, sg):
    return "unknown" if d == 0 else "same" if d == sg else "opposite"


def wa(v, sg):
    return "flat" if v == 0 else "with" if sg * v > 0 else "against"


def yn(v):
    return "yes" if v else "no"


def facts(C, s):
    X, c_ = C.X, C.c; dtf, ttf = c_["dtf"], c_["ttf"]
    new = leg_pullback(X, C.size, s)
    s = dict(s, **new) if new else s
    x, d = X[ttf], X[dtf]; i, sg, nd, A, pb, pbi, E, Ei = (s[k] for k in ("i", "sg", "nd", "A", "pb", "pbi", "E", "Ei"))
    T = pd.Timestamp(x.end.iloc[i]); NOW = T + JST
    r = {}; why = []
    num = lambda v, k=3: "" if v is None or not np.isfinite(v) else round(float(v), k)

    def unknown(cols, reason):
        for q in cols: r[q] = ""
        why.append(f"{'/'.join(cols)}: {reason}")
    n = {k: int(np.searchsorted(X["end"][k], np.datetime64(T), "right")) for k in ("W", "D", "H4", "H1")}
    m1 = X["m1"]; j = int(np.searchsorted(m1.t.values, np.datetime64(T))) - 1
    price = float(max(m1.AskClose.iat[j], m1.BidClose.iat[j] + .004) if sg > 0 else m1.BidClose.iat[j])
    atr = {k: float(X["atr"][k][n[k] - 1]) if n[k] >= 15 else None for k in ("H1", "H4", "D")}
    r.update(time_utc=str(T), time_jst=str(NOW), side="buy" if sg > 0 else "sell", price=num(price), atr_dir_pips=num(100 * A, 1),
             counter_move_atr=num(sg * (E - pb) / A, 2), pullback_extreme=num(pb), pullback_extreme_time_jst=str(m1_jst(X, new["pbm"]) if new else x.t.iloc[pbi]),
             pullback_from="leg end" if new else "no leg: since previous scene", leg_end_time_jst=str(x.t.iloc[Ei]) if new else "",
             trigger_body_atr=num(sg * (x.c.iat[i] - x.o.iat[i]) / X["atr"][ttf][i], 2))
    r["K42_trigger_body_ge_1atr"] = yn(sg * (x.c.iat[i] - x.o.iat[i]) >= X["atr"][ttf][i])
    # directions
    for k, col in (("W", "K07_weekly_dir"), ("D", "K07_daily_dir"), ("H4", "K07_h4_dir"), ("H1", "K07_h1_dir")):
        st = int(X["dir"][k]["state"][n[k] - 1]) if n[k] else 0
        r[col] = rel(st, sg)
        if st == 0: why.append(f"{col}: direction rule has no first break yet")

    # ---- legs
    def leg(b):
        s0 = extreme_bar(X, C.size, b, sg)
        if s0 >= pbi: return None
        S = float((x.l if sg > 0 else x.h).iat[s0]); seg = (x.h if sg > 0 else x.l).values[s0:min(pbi, i - 1) + 1]
        F = float(seg[int(np.argmax(sg * seg))])
        return None if sg * (F - S) <= 0 else (S, F, sg * (F - pb) / (sg * (F - S)))
    org = int(X["dir"][dtf]["origin"][nd - 1])
    whole = leg(org)
    if new: whole = (new["S"], new["E"], sg * (new["E"] - pb) / (sg * (new["E"] - new["S"])))
    last = None
    for b in C.piv[sg][nd - 1]:
        if extreme_bar(X, C.size, b, sg) < Ei: last = leg(b); break
    F = None
    if whole:
        S, F, dep = whole
        r.update(whole_leg_start=num(S), whole_leg_end=num(F), K31_depth_whole_pct=num(100 * dep, 1), K31_reached_50=yn(dep >= .5 - 1e-9),
                 K31_in_50_618=yn(.5 - 1e-9 <= dep <= .618 + 1e-9), K53_beyond_786=yn(dep > .786 + 1e-9))
    else:
        unknown(["whole_leg_start", "whole_leg_end", "K31_depth_whole_pct", "K31_reached_50", "K31_in_50_618", "K53_beyond_786"], "no whole-flow leg before the pullback")
    if last:
        r.update(depth_last_pct=num(100 * last[2], 1), last_in_50_618=yn(.5 - 1e-9 <= last[2] <= .618 + 1e-9))
    else:
        unknown(["depth_last_pct", "last_in_50_618"], "no confirmed last swing before the extreme")

    # ---- flipped level / band at the pullback extreme (find.level_at logic on the direction timeframe)
    w, a = C.window(dtf, nd, c_["far"]); cl = w.c.values; width = .25 * A; lo, hi = pb - .5 * A, pb + .5 * A
    hit = lambda q: q["hi"] >= lo - 1e-9 and q["lo"] <= hi + 1e-9
    flips = []
    for q in find.bands(w, width, "H" if sg > 0 else "L", lo=lo - width, hi=hi + width):
        if q["n"] < 2 or not hit(q): continue
        second = q["bars"][1]; edge, other = (q["hi"], q["lo"]) if sg > 0 else (q["lo"], q["hi"])
        br = np.flatnonzero(sg * (cl[second + 3:] - edge) >= .3 * A)
        if not len(br): continue
        br = second + 3 + int(br[0])
        if (sg * (cl[br:] - other) < -.3 * A).any(): continue
        flips.append(q)
    r["K36_flip_at_pullback"] = yn(flips)
    if flips:
        q = min(flips, key=lambda q: abs((q["lo"] + q["hi"]) / 2 - pb))
        behind = sg * (price - (q["hi"] if sg > 0 else q["lo"])) >= 0
        ahead = sg * ((q["lo"] if sg > 0 else q["hi"]) - price) > 0
        r.update(flip_lo=num(q["lo"]), flip_hi=num(q["hi"]), flip_position="behind" if behind else "ahead" if ahead else "at price")
    else:
        r.update(flip_lo="", flip_hi="", flip_position="none")
    touch = max([q["n"] for q in find.bands(w, width, "HL", lo=lo - width, hi=hi + width) if hit(q)], default=0)
    r.update(K23_band_touches=touch, K23_band_3plus=yn(touch >= 3))

    # ---- owner trendline
    if dtf == "H4":
        t0 = (NOW - H("35D")).normalize(); wl = d.iloc[:nd]; wl = wl[wl.t >= t0].reset_index(drop=True)
    else:
        wl = d.iloc[max(0, nd - 150):nd].reset_index(drop=True)
    L = gen.trendline(wl, sg, A) if len(wl) > 25 else None
    r["K17_line_exists"] = yn(L)
    if L:
        k = int(np.searchsorted(wl.end.values, x.end.values[pbi], "left"))
        val = L["v0"] + L["sl"] * (k - L["s0"])
        if k >= L["s0"]: r["K17_line_touched"] = yn(abs(pb - val) <= .25 * A)
        else: unknown(["K17_line_touched"], "pullback is before the line start")
        r["K17_line_broken"] = yn(L["broke"] is not None)
    else:
        r.update(K17_line_touched="no line", K17_line_broken="no line")

    # ---- walls (K10: daily / weekly levels, H4 band, round yen) and targets
    D_, W_ = X["D"].iloc[:n["D"]], X["W"].iloc[:n["W"]]
    walls = []
    if n["H4"] >= 15:
        v, src = C.major("H4", n["H4"], sg, price, "35D", "182D")
        if v is not None: walls.append((v, src))
    for tf, k, nn, name in (("D", 3, n["D"], "daily swing"), ("W", 2, n["W"], "weekly swing")):
        y = X[tf]; v = (y.h if sg > 0 else y.l).values
        sw = C.memo(("wall", tf, nn, sg), lambda: [float(v[q]) for q in range(k, nn - k) if sg * v[q] >= (sg * v[q-k:q+k+1]).max()])
        c = [q for q in sw if sg * (q - price) > 0]
        if c: walls.append((min(c, key=lambda q: sg * q), name))
    rn = float(np.floor(price) + 1 if sg > 0 else np.ceil(price) - 1)
    r["round_ahead_pips"] = num(100 * sg * (rn - price), 1)
    r["pullback_to_round_or_half_pips"] = num(100 * abs(pb - round(pb * 2) / 2), 1)
    for tag, cand in (("level", walls), ("any", walls + [(rn, "round yen")])):
        if not cand:
            unknown([f"K10_wall_{tag}_{q}" for q in ("pips", "kind", "atr_h1", "atr_h4", "atr_d", "within3_h1", "within3_h4", "within3_d")], "no level ahead inside the data")
            continue
        v, name = min(cand, key=lambda q: sg * q[0]); dist = sg * (v - price)
        r[f"K10_wall_{tag}_pips"] = num(100 * dist, 1); r[f"K10_wall_{tag}_kind"] = name
        for tf, key in (("H1", "h1"), ("H4", "h4"), ("D", "d")):
            if atr[tf]:
                r[f"K10_wall_{tag}_atr_{key}"] = num(dist / atr[tf], 2); r[f"K10_wall_{tag}_within3_{key}"] = yn(dist <= 3 * atr[tf])
            else:
                unknown([f"K10_wall_{tag}_atr_{key}", f"K10_wall_{tag}_within3_{key}"], "fewer than 15 bars for ATR")
    stop = pb - sg * .1 * A; risk = sg * (price - stop)
    r.update(stop=num(stop), risk_pips=num(100 * risk, 1))
    tg = swing_targets(C, n, sg, price)
    t1, src = (tg[0][0], "+".join(tg[0][1]) + " swing") if tg else (None, "")
    r["target1_pips"] = num(100 * sg * (t1 - price), 1) if tg else ""
    r["target_next"] = num(tg[1][0]) if len(tg) > 1 else ""
    r["target_next_pips"] = num(100 * sg * (tg[1][0] - price), 1) if len(tg) > 1 else ""
    r["target_next_from"] = "+".join(tg[1][1]) + " swing" if len(tg) > 1 else ""
    for tag, v, reason in (("1", t1, "no confirmed H1/H4/D swing ahead inside the data"), ("2", F, "no whole-flow leg")):
        if v is None: unknown([f"target{tag}", f"rr{tag}", f"K56_rr{tag}_ge_2"], reason)
        elif sg * (v - price) <= 0:
            r[f"target{tag}"] = num(v); unknown([f"rr{tag}", f"K56_rr{tag}_ge_2"], "price is already beyond the leg extreme")
        else:
            rr = sg * (v - price) / risk
            r.update({f"target{tag}": num(v), f"rr{tag}": num(rr, 2), f"K56_rr{tag}_ge_2": yn(rr >= 2)})
    r["target1_from"] = src

    # ---- M5 double bottom / top at the pullback
    M = X["M5"]; am = X["atr"]["M5"]; nm = int(np.searchsorted(X["end"]["M5"], np.datetime64(T), "right"))
    w0 = int(np.searchsorted(X["end"]["M5"], np.datetime64(x.end.iat[Ei] - (H("1h") if ttf == "H1" else H("15min"))), "right"))
    found = None
    lst = C.dbl[sg]; hiq = bisect_left([q["known"] for q in lst], nm) if False else None
    knowns = C.memo(("known", sg), lambda: [q["known"] for q in lst])
    for q in reversed(lst[:bisect_left(knowns, nm)]):
        if q["i2"] < w0: break
        ext = min(q["p1"], q["p2"]) if sg > 0 else max(q["p1"], q["p2"])
        if q["i1"] >= w0 and abs(ext - pb) <= .5 * am[q["i2"]] + 1e-9: found = q; break
    r["K34_double_at_pullback"] = yn(found)
    cols = ["K28_neck_broken_03atr", "K28_next_bar_continued", "K43_retest_gap_atr", "K43_returned_to_neck", "break_body_atr_m5", "next_body_atr_m5"]
    broke = False
    if not found:
        for q in cols: r[q] = "no shape"
    else:
        cm, om = M.c.values, M.o.values
        u = np.flatnonzero(sg * (cm[found["i2"] + 1:nm] - found["neck"]) > .3 * am[found["i2"] + 1:nm])
        broke = bool(len(u)); r["K28_neck_broken_03atr"] = yn(broke)
        if not broke:
            for q in cols[1:]: r[q] = "not broken"
        else:
            b = found["i2"] + 1 + int(u[0])
            r["break_body_atr_m5"] = num(sg * (cm[b] - om[b]) / am[b], 2)
            if b + 1 < nm:
                r["K28_next_bar_continued"] = yn(sg * (cm[b + 1] - cm[b]) > 0); r["next_body_atr_m5"] = num(sg * (cm[b + 1] - om[b + 1]) / am[b + 1], 2)
                worst = (M.l if sg > 0 else M.h).values[b + 1:nm]; worst = worst.min() if sg > 0 else worst.max()
                gap = sg * (worst - found["neck"]) / am[b]
                r["K43_retest_gap_atr"] = num(gap, 2); r["K43_returned_to_neck"] = yn(gap <= 0)
            else:
                unknown(cols[1:4] + cols[5:], "the break bar is the last closed bar")
    # ---- triple grounds
    axes = [None if not whole else r["K31_in_50_618"] == "yes", broke, bool(flips)]
    r["K29_axis_A_zone"] = "" if axes[0] is None else yn(axes[0]); r["K29_axis_B_shape"] = yn(axes[1]); r["K29_axis_C_flip"] = yn(axes[2])
    if axes[0] is None: unknown(["K30_axis_count"], "axis A unknown")
    else: r["K30_axis_count"] = int(sum(axes))

    # ---- indicators
    for tf, p in (("H1", "h1"), ("H4", "h4")):
        (mac, sig, his, rsi), s20, s75 = C.ind[tf]; k = n[tf] - 1; close = float(X[tf].c.iat[k])
        for name, s, need in (("sma20", s20, 20), ("sma75", s75, 75)):
            if k + 1 >= need: r[f"{p}_{name}"] = wa(close - s[k], sg)
            else: unknown([f"{p}_{name}"], f"fewer than {need} bars")
        if k + 1 >= 35:
            r[f"{p}_macd_sign"] = wa(mac.iat[k], sg); r[f"{p}_macd_slope"] = wa(mac.iat[k] - mac.iat[k-1], sg); r[f"{p}_macd_hist_slope"] = wa(his.iat[k] - his.iat[k-1], sg)
            v = float(rsi.iat[k]); r[f"{p}_rsi"] = num(v, 1); r[f"{p}_rsi_zone"] = "over70" if v > 70 else "under30" if v < 30 else "middle"
        else:
            unknown([f"{p}_macd_sign", f"{p}_macd_slope", f"{p}_macd_hist_slope", f"{p}_rsi", f"{p}_rsi_zone"], "fewer than 35 bars")

    # ---- last 24 h, events, intervention, yields, clock
    m0 = int(np.searchsorted(X["end"]["M5"], np.datetime64(T - H("24h")), "right"))
    if atr["D"]:
        v = float((M.h.values[m0:nm].max() - M.l.values[m0:nm].min()) / atr["D"])
        r["K06_range24h_over_daily_atr"] = num(v, 2); r["range24h_ge_2_daily_atr"] = yn(v >= 2)
        r["move24h_vs_side"] = wa(float(M.c.iat[nm - 1] - M.o.iat[m0]), sg)
    else:
        unknown(["K06_range24h_over_daily_atr", "range24h_ge_2_daily_atr", "move24h_vs_side"], "fewer than 15 completed days")
    cal = C.cal
    if T <= CAL_END:
        near = cal[(cal.utc >= T - H("60min")) & (cal.utc <= T + H("60min"))]
        r["K03_us_event_60min"] = yn(len(near)); r["us_events"] = "+".join(sorted(set(near.Event))) if len(near) else "none"
    else:
        unknown(["K03_us_event_60min", "us_events"], "after the last row of the event table")
    unknown(["K03_japan_event_60min"], "Japan releases / BOJ not collected")
    r["K05_in_158_162"] = yn(158 <= price <= 162)
    us, jp = C.yl
    nyd = (T.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + H("7h")).normalize()
    u = us[us.index < nyd]; j_ = jp[jp.index <= (nyd.to_period("M") - 1).to_timestamp()]
    if len(u) > 21 and len(j_):
        j20 = jp[jp.index <= (u.index[-21].to_period("M") - 1).to_timestamp()]
        diff = float(u.iloc[-1] - j_.iloc[-1]); ch = diff - float(u.iloc[-21] - j20.iloc[-1])
        r.update(yield_gap=num(diff, 2), yield_gap_change20=num(ch, 2), K01_yield_gap_dir=wa(round(ch, 6), sg))
    else:
        unknown(["yield_gap", "yield_gap_change20", "K01_yield_gap_dir"], "FRED files do not cover the date")
    r.update(hour_jst=NOW.hour, weekday_jst=NOW.day_name()[:3])
    r["unknown_reasons"] = "; ".join(why)
    return r


# ---------------- run ----------------
def build(m1, asof, size):
    X = prepare(m1, asof); fun, sc = scan(X, size)
    return X, fun, sc


def main(argv):
    global CAL, YL, CAL_END
    size = argv[0]
    banner = conditions_gate.require(HERE)
    m1 = gen.load_m1(); CAL = gen.calendar()[["utc", "Event"]]; YL = gen.yields(); CAL_END = CAL.utc.max()
    cal_all, yl_all = CAL, YL
    X, fun, sc = build(m1, m1.t.iloc[-1] + H("1min"), size)
    C = Ctx(X, size); out = HERE / "tables"
    if "--cut" in argv:
        full = pd.read_csv(out / f"scenes_{size}.csv", dtype=str, keep_default_na=False)
        pick = np.sort(np.random.default_rng(SEED).choice(len(sc), 20, replace=False)); rows = []
        for k in pick:
            s = sc[k]; T = pd.Timestamp(X[SIZES[size]["ttf"]].end.iloc[s["i"]])
            X2, _, sc2 = build(m1[m1.t < T].reset_index(drop=True), T, size)
            same_list = [(q["i"], q["sg"]) for q in sc2] == [(q["i"], q["sg"]) for q in sc[:k + 1]]
            b = facts(C, s)
            CAL = cal_all[cal_all.utc <= T + H("60min")]; YL = tuple(y[y.index < T] for y in yl_all)     # later yields and later-than-window releases removed too
            a = facts(Ctx(X2, size), sc2[-1]); CAL, YL = cal_all, yl_all
            diff = [q for q in set(a) | set(b) if str(a.get(q)) != str(b.get(q))]
            saved = full.iloc[k]; diff_saved = [q for q in b if str(b[q]) != saved[q]]
            rows.append(dict(scene=int(k), time_utc=str(T), scene_list_identical=same_list, facts_differ=" ".join(diff), saved_row_differs=" ".join(diff_saved), columns=len(b)))
        R = pd.DataFrame(rows); R.to_csv(out / f"cutcheck_{size}.csv", index=False)
        print(size, "cut-off check:", int((R.scene_list_identical & (R.facts_differ == "") & (R.saved_row_differs == "")).sum()), "of", len(R), "identical")
        print(R[(R.facts_differ != "") | (R.saved_row_differs != "") | ~R.scene_list_identical].to_string() if ((R.facts_differ != "") | (R.saved_row_differs != "") | ~R.scene_list_identical).any() else "no differences")
        return
    rows = [facts(C, s) for s in sc]
    cols = list(dict.fromkeys(q for r in rows for q in r)); cols.remove("unknown_reasons"); cols.append("unknown_reasons")
    seen = {}
    for r in rows:                                   # how many scenes share one leg end (they are not independent)
        key = (r["side"], r["whole_leg_start"], r["whole_leg_end"]); seen[key] = seen.get(key, 0) + 1
        r["scene_no_same_leg_end"] = seen[key] if r["whole_leg_end"] != "" else ""
    cols.insert(len(cols) - 1, "scene_no_same_leg_end")
    pd.DataFrame(rows)[cols].to_csv(out / f"scenes_{size}.csv", index=False)
    pd.DataFrame([dict(size=size, **fun)]).to_csv(out / f"funnel_{size}.csv", index=False)
    print(fun)
    for k in ("W", "D", "H4", "H1"):
        s = X["dir"][k]["state"]; j = int(np.argmax(s != 0))
        print("direction first known", k, str(X[k].end.iloc[j]) if s.any() else "never", "| zero states after that:", int((s[j:] == 0).sum()))


if __name__ == "__main__":
    main(sys.argv[1:])
