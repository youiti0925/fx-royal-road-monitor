"""v4 (実験; observation only). Every one of the 45 required items in the enter/skip decision, as the material words it.
NO outcome: nothing after the entry minute is read for any value, printed or drawn.
python -B v4.py scan A B     months A..B-1 (0 = 2022-02) -> tables/chunks/mom_MM.csv (one row per candidate moment)
python -B v4.py cut A B      rebuild entries A..B-1 of the fixed 20 with all later minutes removed -> tables/cut_A.csv
AI assumptions: ../tables/rules_45.csv. G1 of v3_count is NOT used."""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "research_pdca/upper_fix/code"), str(ROOT / "research_pdca/missing_items/code"),
                str(ROOT / "research_pdca/dir_warmup/code")]
import conditions_gate                                    # noqa: E402
# This script computes NO results (no win/loss, no pips gained), so it does not call require(): since M452-M454 require() stops
# while any item is part/no. It only attaches the same count line to every table. It does not import the gated v2/v3/scenes scripts;
# the small pieces of their geometry it needs are copied below. A script that scores outcomes must call require() first.
BANNER = conditions_gate.check(HERE)[1]
import upper, items, warm, dow                            # noqa: E402  (read only, none of them is gated)
from upper import gen, np, pd                             # noqa: E402
import own                                                # noqa: E402

JST = pd.Timedelta("9h")
SEED = 20261229
Z = .03                         # zone = line +- 3 pips (v3)
BUF = .01                       # "just outside" = spread + 1 pip (AI)
MAX_SPREAD = 3.0                # AI
LIFE = 288                      # AI: a broken line waits 24 h of M5 bars
DTF = dict(BIG="H4", SMALL="H1")   # stated timeframe
TRIG = dict(BIG="H1", SMALL="M15")  # indicator timeframe (AI)
KTF = dict(BIG="D", SMALL="H4")  # "higher timeframe" for K27 / K50 Q3 (AI)
MIN_H = dict(BIG=15.0, SMALL=10.0)  # AI: smallest pattern height in pips
LINES = dict(BIG=("H1",), SMALL=("H1", "M15"))
MONTHS = [pd.Timestamp("2022-02-01") + pd.DateOffset(months=i) for i in range(25)]
ORDER = ["K03", "K05", "K06", "K08", "K09", "K10", "K14", "K15", "K23", "K24", "K25", "K27", "K28", "K30", "K33", "K34",
         "K40", "K42", "K43", "K45", "K48", "K49", "K50", "K56"]          # material step order (CORE step, then id)
PRE = ["A_time", "A_geo"]       # AI filters / v3 entry geometry (not material items), applied first
NAME = dict(K03="指標の前後60分", K05="介入帯は買い禁止", K06="急落中は入らない", K08="上の足に逆らわない", K09="上の足の帯まで戻った",
            K10="日足・週足の壁/キリ番が近い", K14="押し安値を実体で割った", K15="ダウの向きと同じ", K23="横線の4つの条件",
            K24="帯で反転の足を待つ", K25="収束の中は入らない", K27="抜けの3つの印", K28="実体で0.3ATR抜け+次の足",
            K30="3つの根拠が2つ以上", K33="首を実体で抜けた型", K34="二つの山/底の差0.5ATR以内", K40="帯の中の反転の足",
            K42="確認足(実体ATR×1)", K43="戻りの深さと回数", K45="スクイーズ中は待つ", K48="サインが割れたら見送り",
            K49="5軸が3以上", K50="6つの質問が全部○", K56="RR 2.0以上", A_time="時間・差の除外(AI)", A_geo="線/型が戻りの中(v3の形)")
ALT = dict(K10_h4="K10 を4時間足ATR×3に", K10_d="K10 を日足ATR×3に", K10_half="K10 のキリ番に .50 も入れる",
           K23_round_free="K23 のキリ番を条件から外す(点数扱いの一部)", K23_grade="K23 を点数扱い(外さない)", K15_strict="K15 をダウの形も同じ向き必須に",
           K50_q3_unknown="K50 の3問目: 上の足が決めないでも可", K06_side="K06 を逆張り側だけ+急騰にも", K40_nozone="K40 で帯の中を求めない",
           K42_sign="K42 を反転の足そのものに限る", K43_line="K43 の深さを『線を割り込んだ深さ』に", K30_weakbreak="K30 の軸Cで『強く抜けた』を0.3ATRのままに")


def prepare(m1, asof):
    """copy of scenes_v2 broad.prepare (closed bars up to asof)."""
    F = gen.frames(m1)
    q = own.bars(m1, "M15")
    F["M15"] = pd.DataFrame(dict(t=pd.DatetimeIndex(q["start"]) + JST, end=pd.DatetimeIndex(q["end"]), **{k: q[k] for k in "ohlc"}))
    X = {k: F[k][F[k].end <= asof].reset_index(drop=True) for k in ("H4", "H1", "M15", "M5")}
    D, W = gen.daily_weekly(X["H1"])
    D["end"] = D.t + pd.Timedelta("22h"); W["end"] = W.t + pd.Timedelta("4D22h")
    X["D"] = D[D.end <= asof].reset_index(drop=True); X["W"] = W[W.end <= asof].reset_index(drop=True)
    X["atr"] = {k: gen.atr(X[k]) for k in ("H4", "H1", "M15", "M5", "D")}
    return X


class Bars:
    """copy of m5_v2 D: arrays of the minutes and of the M5 bars."""
    def __init__(self, m1, asof):
        X = self.X = prepare(m1, asof)
        u = "datetime64[ns]"
        self.t = m1.t.values.astype(u)
        self.m = {k: m1[k].values for k in ("BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow")}
        self.end = {k: X[k].end.values.astype(u) for k in ("W", "D", "H4", "H1", "M15", "M5")}
        x = X["M5"]
        self.o, self.h, self.l, self.c = (x[k].values for k in "ohlc"); self.a = X["atr"]["M5"]; self.n = len(x)
        self.mirror = (-self.h, -self.l, -self.c, -self.o)                   # sells are read upside down
        start = self.end["M5"] - np.timedelta64(5, "m")
        self.hole = np.r_[False, np.diff(start) > np.timedelta64(60, "m")]   # market gap before this bar (AI)

    def minute(self, when):
        return int(np.searchsorted(self.t, when, "left"))


def week_edge(t):
    """last hour before the weekly close (Fri 17:00 New York) or first hour after the open (AI)."""
    ny = pd.Timestamp(t).tz_localize("UTC").tz_convert("America/New_York")
    return (ny.dayofweek == 4 and ny.hour >= 16) or (ny.dayofweek == 6 and ny.hour <= 17)


def mir(d, sg):
    return (d.l, d.h, d.c, d.o) if sg > 0 else d.mirror


def entry_at(c, r, k):
    """market entry at the first minute after M5 bar k. None if there is no such minute."""
    d = c.d
    km = d.minute(d.end["M5"][k])
    if km >= len(d.t): return None
    m = d.m
    e = float(m["AskOpen"][km] if r["sg"] > 0 else m["BidOpen"][km])
    return km, e, max(float(m["AskOpen"][km] - m["BidOpen"][km]), .004)


class C:
    def __init__(self, m1, asof):
        d = self.d = Bars(m1, asof)
        X = self.X = d.X
        Dw, Ww = warm.build(asof)                                   # D / W from 2015, cut at asof (direction only, M446)
        self.wbars = dict(D=Dw, W=Ww)
        self.bars = dict(H4=X["H4"], H1=X["H1"], D=Dw)
        self.tfend = {k: v.end.values.astype("datetime64[ns]") for k, v in self.bars.items()}
        self.legc = {}
        self.events, self.macro = items.load_events(), items.load_macro()
        self.P6 = [tuple((p[0], int(p[1]), float(p[2])) for p in P[-6:])
                   for P in gen.reversal({"h": d.h, "l": d.l, "a": d.a}, 2.0)]
        self.memo = {}
        self.arr = {k: (x.o.values, x.h.values, x.l.values, x.c.values) for k, x in self.X.items() if k in ("H4", "H1", "M15", "M5", "D", "W")}
        self.ends = {k: self.X[k].end.values.astype("datetime64[ns]") for k in ("W", "D", "H4", "H1", "M15", "M5")}
        self.wend = {k: x.end.values.astype("datetime64[ns]") for k, x in self.wbars.items()}
        self.hpiv = dow.pivots(self.X["H1"])

    def legof(self, tf, n):
        if (tf, n) not in self.legc: self.legc[(tf, n)] = upper.leg(self.bars[tf].iloc[:n])
        return self.legc[(tf, n)]

    def side(self, tf, k):
        """v3 / M447: direction of the upper_fix leg, retraced more than 61.8% -> 0. -> (+1/-1/0, retraced, leg direction)."""
        d = self.d; end = self.tfend[tf]
        n = int(np.searchsorted(end, d.end["M5"][k], "right"))
        if n < 30: return 0, np.nan, 0
        g = self.legof(tf, n); up = g["up"]
        k0 = int(np.searchsorted(d.end["M5"], end[n - 1], "right"))
        F, pb = up * g["E"], up * g["deepest"]
        lo, hi = mir(d, up)[0][k0:k + 1], mir(d, up)[1][k0:k + 1]
        if len(hi):
            j = int(np.argmax(hi))
            if hi[j] > F: F, pb = float(hi[j]), float(lo[j + 1:].min()) if j + 1 < len(lo) else float(hi[j])
            else: pb = min(pb, float(lo.min()))
        ret = (F - pb) / (F - up * g["S"]) if F > up * g["S"] else 1.0
        return (0 if ret > .618 else up), round(float(ret), 3), up

    def flow(self, size, sg, k):
        """v3: -> dict(S, F = flow extreme up to bar k, fbar, pb, leg) or a reason string."""
        d, tf = self.d, DTF[size]
        n = int(np.searchsorted(d.end[tf], d.end["M5"][k], "right"))
        if n < 30: return "noleg"
        g = self.legof(tf, n)
        if g["up"] != sg: return "legdir"
        j0 = int(np.searchsorted(d.end["M5"], (self.X[tf].t.iat[g["e"]] - JST).to_datetime64(), "right"))
        if j0 > k: return "noleg"
        ext = d.h if sg > 0 else d.l
        fbar = j0 + int(np.argmax(sg * ext[j0:k + 1]))
        F = float(ext[fbar])
        adv = (d.l if sg > 0 else d.h)[fbar + 1:k + 1]
        if not len(adv): return "nopull"
        return dict(S=g["S"], F=F, fbar=fbar, pb=float(adv.min() if sg > 0 else adv.max()), leg=g)

    def m(self, key, fn):
        if key not in self.memo: self.memo[key] = fn()
        return self.memo[key]

    def n_at(self, tf, T):
        return int(np.searchsorted(self.ends[tf], T, "right"))

    def bars_(self, tf, n, last=300):
        return self.X[tf].iloc[max(0, n - last):n].reset_index(drop=True)

    # ---- direction of one timeframe: M447 leg (K15) and Dow structure (K13/K14) ----
    def struct(self, tf, T):
        src = self.wbars[tf] if tf in ("D", "W") else self.X[tf]          # D/W from 2015: direction only (M446)
        end = self.wend[tf] if tf in ("D", "W") else self.ends[tf]
        n = int(np.searchsorted(end, T, "right"))

        def f():
            x = src.iloc[max(0, n - 300):n].reset_index(drop=True)
            s = upper.structure(x); sw = upper.swings(x)
            H = [q for q in sw if q[0] == 1]; L = [q for q in sw if q[0] == -1]
            broke = 0                                                      # K14: side whose trend was ended by a body close
            if s["state"] == 3: broke = 1 if H[-1][2] > H[-2][2] else -1
            return dict(state=s["state"] if s["state"] in (1, -1) else 0, word=s["word"], why=s["why"], broke=broke,
                        swings=[(int(q[0]), str(x.t.iat[q[1]]), q[2]) for q in sw[-6:]])
        return self.m(("st", tf, n), f)

    def tfdir(self, tf, k):
        """-> (leg side +1/-1/0, structure dict, combined: the direction if the structure is not opposite else 0)."""
        side = 0 if tf == "W" else self.side(tf, k)[0]
        st = self.struct(tf, self.d.end["M5"][k])
        comb = side if st["state"] != -side else 0
        return side, st, comb

    # ---- cached context ----
    def frames(self, T, keys=("W", "D", "H4", "H1")):
        return {q: self.bars_(q, self.n_at(q, T), 1500 if q in ("H1", "H4") else 800) for q in keys}

    def levels(self, tf, T):
        up = {"H4": "D", "D": "W"}[tf]
        n, nu = self.n_at(tf, T), self.n_at(up, T)

        def f():
            if n < 30 or nu < 6: return []
            return upper.levels({tf: self.bars_(tf, n, 1500), up: self.bars_(up, nu, 800)}, tf)
        return self.m(("lv", tf, n, nu), f)

    def tlines(self, tf, T):
        """K17/K18/K22: owner rule line (lowest low / highest high of the window, ends >= 20 bars apart, >= 2 touches without the ends),
        no body close between the ends (AI, K21 undecided). Steepest unbroken of the longest window that has one."""
        n = self.n_at(tf, T)

        def f():
            o, h, l, c = self.arr[tf]; res = {}
            A = float(self.X["atr"][tf][n - 1]) if n else 0
            for sg in (1, -1):
                live = None; counts = dict(owner=0, kept=0)
                for N in ((150, 60) if tf == "D" else (210, 120, 60)):
                    a = max(0, n - N)
                    if n - a < 30: continue
                    q = owner_lines(sg * (l if sg > 0 else h)[a:n], sg * c[a:n], A)
                    counts["owner"] += len(q); kept = [v for v in q if v["clean"]]; counts["kept"] += len(kept)
                    for v in kept:
                        v.update(s0=v["s0"] + a, e=v["e"] + a, touches=[i + a for i in v["touches"]])
                    alive = []
                    for v in kept:
                        ln = sg * l[v["s0"]] if False else None
                        line = (sg * (l if sg > 0 else h)[v["s0"]]) + v["sl"] * (np.arange(v["e"] + 1, n) - v["s0"])
                        if not (sg * c[v["e"] + 1:n] < line - 1e-9).any(): alive.append(v)
                    if alive and live is None:
                        v = max(alive, key=lambda v: v["sl"])                                 # K18
                        p0 = float((l if sg > 0 else h)[v["s0"]])
                        live = dict(sg=sg, s0=v["s0"], e=v["e"], touches=v["touches"], p0=p0, slope=float(sg * v["sl"]),
                                    now=float(p0 + sg * v["sl"] * (n - v["s0"])), N=N,
                                    others=[(w["s0"], w["e"], float(sg * w["sl"])) for w in alive if w is not v][:8])
                        break
                res[sg] = dict(line=live, **counts)
            res["A"] = A
            return res
        return self.m(("tl", tf, n), f)

    def swinglevels(self, T):
        nd, nw = self.n_at("D", T), self.n_at("W", T)

        def f():
            c = []
            D, W = self.bars_("D", nd, 800), self.bars_("W", nw, 200)
            for x, name, k in ((D, "日足の山谷", 5), (W, "週足の山谷", 2)):
                c += [(p, name) for p, _ in upper.pivots_k(x, k)]
            if nd:
                r = D.iloc[-5:]
                c += [(float(r.h.max()), "直近5日の高値"), (float(r.l.min()), "直近5日の安値")]
            return c
        return self.m(("sl", nd, nw), f)

    def crisis(self, T):
        n1, n4 = self.n_at("H1", T), self.n_at("H4", T)
        return self.m(("cr", n1, n4), lambda: upper.sharp_move(dict(H1=self.bars_("H1", n1, 100), H4=self.bars_("H4", n4, 1500))))

    def converge(self, tf, T):
        n = self.n_at(tf, T)

        def f():
            x = self.bars_(tf, n, 300)
            up, lo = items.swing_pair(x)
            r = items.k25(x, up, lo)
            r["pts"] = None if up is None else dict(upper=(str(x.t.iat[up[0]]), up[1], str(x.t.iat[up[2]]), up[3]),
                                                    lower=(str(x.t.iat[lo[0]]), lo[1], str(x.t.iat[lo[2]]), lo[3]))
            return r
        return self.m(("cv", tf, n), f)

    def ind(self, tf, T, sg):
        n = self.n_at(tf, T)

        def f():
            x = self.bars_(tf, n, 600)
            return dict(k45=items.k45(x, sg), ma=items.ma_side(x, sg), state=items.market_state(x)["state"])
        return self.m(("in", tf, n, sg), f)

    def cand(self, tf, T):
        n = self.n_at(tf, T)

        def f():
            x = self.bars_(tf, n, 300)
            return items.candle(x, len(x) - 1, items.atr(x))
        return self.m(("cd", tf, n), f)

    def fib_leg(self, tf, k, sg):
        g = None
        n = int(np.searchsorted(self.tfend[tf], self.d.end["M5"][k], "right"))
        if n >= 30: g = self.legof(tf, n)
        return g if g and g["up"] == sg else None


def owner_lines(low, close, A):
    """low / close are side-signed (support seen from below). Owner rule M039; 'clean' = no body close through between the ends (AI)."""
    n = len(low)
    loc = [i for i in range(2, n - 2) if low[i] <= low[i - 2:i + 3].min()]
    s0 = int(np.argmin(low)); out = []
    for e in loc:
        if e - s0 < 20: continue
        sl = (low[e] - low[s0]) / (e - s0)
        if sl < 0: continue
        ln = low[s0] + sl * (np.arange(n) - s0); tc = []
        for i in loc:
            if s0 + 4 <= i <= e - 4 and abs(low[i] - ln[i]) <= .25 * A and (not tc or i - tc[-1] >= 4): tc.append(i)
        if len(tc) < 2: continue
        out.append(dict(s0=s0, e=e, sl=float(sl), touches=tc, clean=not (close[s0:e + 1] < ln[s0:e + 1] - .001).any()))
    return out


# ======================= candidates =======================
def flip_cands(c, tf):
    d = c.d; out = []
    x = c.X[tf]; he = c.ends[tf]
    T, B = dow.pivots(x)
    cl, op, a = d.c, d.o, d.a
    for sg, S, price in ((1, T, x.h.values), (-1, B, x.l.values)):
        for q in sorted(S):
            if q + 5 >= len(x): continue
            known = int(np.searchsorted(d.end["M5"], he[q + 5], "right")) - 1
            line = float(price[q]); L = sg * line
            a0, z = max(known + 1, 1), min(known + 1 + 2000, d.n - 1)          # watched about a week (AI)
            if a0 >= z: continue
            body = sg * (cl[a0:z] - op[a0:z]) > 0
            prev = sg * cl[a0 - 1:z - 1]
            plain = np.flatnonzero((sg * cl[a0:z] > L) & body & (prev <= L))
            thr = L + .3 * a[a0:z]
            strong = np.flatnonzero((sg * cl[a0:z] >= thr) & body & (sg * (cl[a0 + 1:z + 1] - cl[a0:z]) > 0) & (prev < thr))
            i2 = a0 + int(strong[0]) if len(strong) else None
            i1 = a0 + int(plain[0]) if len(plain) else None
            base = dict(type="flip", kind="flip", sg=sg, line=round(line, 3), line_tf=tf, q=int(q), height=None, pts=None)
            if i2 is not None: out.append(dict(base, brk=i2, k28=True, stop_k=i2 + LIFE, cid=f"F{tf}{int(q)}{'U' if sg > 0 else 'D'}"))
            if i1 is not None and (i2 is None or i1 < i2):
                out.append(dict(base, brk=i1, k28=False, stop_k=min(i1 + LIFE, i2 if i2 is not None else d.n), cid=f"F{tf}{int(q)}{'U' if sg > 0 else 'D'}w"))
    return out


def shapes(c, i, sg):
    """M5 shapes whose neck was closed beyond by bar i (mirrored for sells). -> list of dicts (H&S, else triple, else double)."""
    d = c.d
    lo, hi, cl, op = mir(d, sg)
    q = c.P6[i - 1]; want = "H" if sg > 0 else "L"
    if len(q) < 2: return []
    k = len(q) - 1
    if q[k][0] != want: k -= 1
    if k < 1: return []
    N, L1 = q[k], q[k - 1]; neck = sg * N[2]; iN = N[1]; a = d.a[i]
    if iN >= i or not cl[i] > neck: return []
    i2 = iN + 1 + int(np.argmin(lo[iN + 1:i + 1])); v2_ = lo[i2]; v1 = sg * L1[2]
    if k >= 3:
        LS, N1 = q[k - 3], q[k - 2]; vs, n1 = sg * LS[2], sg * N1[2]
        if v1 < min(vs, v2_) - .5 * a and abs(vs - v2_) <= a and abs(n1 - neck) <= a:            # AI (K35 undecided)
            return [dict(kind="hs", neck=max(n1, neck), end=v2_, deep=v1, diff=abs(vs - v2_) / a,
                         pts=[("LS", LS[1], vs), ("N1", N1[1], n1), ("head", L1[1], v1), ("N2", iN, neck), ("RS", i2, v2_)])]
        lows = [vs, v1, v2_]; lvl = max(n1, neck)
        if max(lows) - min(lows) <= .5 * a and cl[i] > lvl:                                        # triple (K33, 0.5 ATR)
            return [dict(kind="triple", neck=lvl, end=v2_, deep=min(lows), diff=(max(lows) - min(lows)) / a,
                         pts=[("L1", LS[1], vs), ("N1", N1[1], n1), ("L2", L1[1], v1), ("N2", iN, neck), ("L3", i2, v2_)])]
    if abs(v2_ - v1) <= 1.0 * a:                                                                   # K34 tests 0.5 later
        return [dict(kind="double", neck=neck, end=v2_, deep=min(v1, v2_), diff=abs(v2_ - v1) / a,
                     pts=[("L1", L1[1], v1), ("neck", iN, neck), ("L2", i2, v2_)])]
    return []


def pattern_cands(c, lo_i, hi_i):
    """neck breaks with bar in [lo_i, hi_i). One candidate per shape: the first K28 break; an earlier weak close is kept apart."""
    d = c.d; out = []
    for sg in (1, -1):
        lo, hi, cl, op = mir(d, sg)
        bars = np.flatnonzero(cl[lo_i:min(hi_i, d.n - 1)] > op[lo_i:min(hi_i, d.n - 1)]) + lo_i
        got = {}
        for i in bars:
            i = int(i)
            if i < 40: continue
            for p in shapes(c, i, sg):
                iN = [b for nm, b, _ in p["pts"] if nm in ("neck", "N2")][0]
                key = (iN, p["kind"] == "hs")
                thr = p["neck"] + .3 * d.a[i]
                strong = bool(cl[i] >= thr and (cl[iN + 1:i] < thr).all() and cl[i + 1] > cl[i])
                weak = bool((cl[iN + 1:i] <= p["neck"]).all())
                if not (strong or weak): continue
                g = got.setdefault(key, {})
                if strong and "s" not in g: g["s"] = (i, p)
                elif weak and not strong and "w" not in g: g["w"] = (i, p)
        for key, g in got.items():
            for tag, (i, p) in g.items():
                if tag == "w" and "s" in g and g["s"][0] <= i: continue
                first = min(b for _, b, _ in p["pts"])
                height = p["neck"] - p["deep"]
                if d.hole[first + 1:i + 2].any(): continue
                out.append(dict(type="pattern", kind=p["kind"], sg=sg, line=round(sg * p["neck"], 3), line_tf="M5", q=int(first), brk=i,
                                k28=tag == "s", stop_k=i + LIFE if tag == "w" and "s" not in g else (g["s"][0] if tag == "w" else i + LIFE),
                                height=float(height), deep=float(sg * p["deep"]), end=float(sg * p["end"]), diff=float(p["diff"]),
                                pts=[(nm, int(b), float(sg * v)) for nm, b, v in p["pts"]],
                                cid=f"P{'U' if sg > 0 else 'D'}{key[0]}{'h' if key[1] else ''}{'' if tag == 's' else 'w'}"))
    return out


def moments(c, r):
    """(k, retest?): the bar right after the break (breakout entry) and every return to the zone with a turning bar (K24)."""
    d, sg, i = c.d, r["sg"], r["brk"]
    lo, hi, cl, op = mir(d, sg); L = sg * r["line"]
    end = min(r["stop_k"], i + LIFE, d.n)
    out = []
    if i + 1 < end: out.append((i + 1, False))
    left = bool(cl[i] > L + Z)
    for k in range(i + 1, end):
        if r["type"] == "pattern" and hi[k] >= L + r["height"] - 1e-9: break          # already ran the pattern height
        if cl[k] < L - Z: break
        if k >= i + 2 and left and L - Z <= lo[k] <= L + Z and cl[k] > L and cl[k] > op[k]:
            got = entry_at(c, r, k)
            if got and abs(got[1] - r["line"]) <= Z + 1e-9:
                out.append((k, True))
                if len(out) >= 13: break
        left = left or cl[k] > L + Z
    return out


def touches(c, r):
    """separate times the line held (before the break) and body breaks of the line, last 10 days of the line timeframe (AI)."""
    d, sg = c.d, r["sg"]; tf = r["line_tf"] if r["line_tf"] != "M5" else "M15"

    def f():
        o, h, l, cl_ = c.arr[tf]; z = c.n_at(tf, d.end["M5"][r["brk"] - 1])
        a = max(0, z - (240 if tf == "H1" else 960))
        ext = sg * (h if sg > 0 else l)[a:z]; close = sg * cl_[a:z]; L = sg * r["line"]
        out = []; last = None; left = True
        for k in range(len(ext)):
            if L - Z - 1e-9 <= ext[k] <= L + Z + 1e-9 and close[k] <= L + Z:
                if last is None or (left and k - last > 3): out.append(a + k)
                last = k; left = False
            elif ext[k] < L - Z: left = True
        side = np.where(close > L + Z, 1, np.where(close < L - Z, -1, 0)); side = side[side != 0]
        return out, int((np.diff(side) != 0).sum())
    return c.m(("tc", tf, r["sg"], r["line"], r["brk"]), f)


def zones_at(c, T, k, sg, dtf):
    zones = []
    for tf in ("H4", "D"):
        for z in c.levels(tf, T):
            zones.append((z["lo"], z["hi"], f"{'4時間' if tf == 'H4' else '日'}足の帯"))
    g4 = c.fib_leg("H4", k, sg)
    if g4:
        rng = g4["E"] - g4["S"]; u, w = sorted((g4["E"] - .5 * rng, g4["E"] - .618 * rng))
        zones.append((u, w, "4時間足の波の50-61.8%"))
    tl = {tf: c.tlines(tf, T) for tf in dict.fromkeys((dtf, "H4", "D"))}
    for tf in ("H4", "D"):
        q = tl[tf][sg]["line"]
        if q: zones.append((q["now"], q["now"], f"{'4時間' if tf == 'H4' else '日'}足の斜め線"))
    return zones, tl


# ======================= evaluation of one moment, one size =======================
def evaluate(c, size, r, k, retest, pats):
    d, sg = c.d, r["sg"]; dtf = DTF[size]
    T = d.end["M5"][k]; Tt = pd.Timestamp(T)
    got = entry_at(c, r, k)
    if got is None: return None
    km, e, spread = got
    lo, hi, cl, op = mir(d, sg); L = sg * r["line"]; i = r["brk"]; a5 = float(d.a[i])
    f, v = {}, {}

    # AI filters
    f["A_time"] = bool(not d.hole[i + 1:k + 1].any() and d.t[km] - T <= np.timedelta64(60, "m") and not week_edge(d.t[km]) and 100 * spread <= MAX_SPREAD + 1e-9)

    # ---- directions (K07 record, K08, K13, K14, K15) ----
    sides = {q: c.tfdir(q, k) for q in ("D", "H4", "H1")}
    wst = c.struct("W", T)
    stated = sides[dtf]
    v["dirs"] = dict(W=dict(leg=None, st=wst["word"]), **{q: dict(leg=sides[q][0], st=sides[q][1]["word"]) for q in sides})
    v["swings"] = stated[1]["swings"]
    f["K08"] = all(sides[q][0] != -sg and sides[q][1]["state"] != -sg for q in ("D", "H4"))
    f["K14"] = stated[1]["broke"] != sg
    f["K15"] = stated[0] == sg and stated[1]["state"] != -sg
    f["K15_strict"] = stated[0] == sg and stated[1]["state"] == sg

    # ---- leg, pullback, geometry ----
    g = c.flow(size, sg, k)
    seg_lo = max(0, (i - LIFE) if r["type"] == "flip" else r["q"])
    peak = i + int(np.argmax(hi[i:k])) if i < k else k
    ret = float(lo[peak + 1:k + 1].min()) if peak < k else float(lo[k])
    if isinstance(g, str):
        F = S = None; pb = float(sg * lo[seg_lo:k + 1].min()); depth = None
        f["A_geo"] = g in ("legdir", "noleg")
    else:
        F, S, pb = g["F"], g["S"], g["pb"]
        depth = float(sg * (F - pb) / (sg * (F - S))) if sg * (F - S) > 0 else None
        if r["type"] == "flip":
            he = c.ends[r["line_tf"]]
            f["A_geo"] = bool(he[r["q"]] > d.end["M5"][g["fbar"]] and sg * (F - r["line"]) > 0 and sg * (r["line"] - S) > 0)
        else:
            first = min(b for _, b, _ in r["pts"])
            f["A_geo"] = bool(first > g["fbar"] and abs(r["deep"] - pb) <= max(.5 * a5, .03) + 1e-9)
    if r["type"] == "pattern": pb_zone = r["deep"]
    elif F is None: pb_zone = pb
    else: pb_zone = pb
    v.update(F=F, S=S, pb=pb_zone, depth=None if depth is None else round(100 * depth, 1))

    # ---- K03 / K05 / K06 ----
    k3 = items.k03(Tt, c.events)
    f["K03"] = k3["value"] != "yes"
    v["k03"] = dict(names=k3["n"]["窓の中"], before=k3["n"]["直前の発表は何分前"], after=k3["n"]["次の発表は何分後"])
    f["K05"] = not (sg > 0 and e >= 158.0)
    cr = c.crisis(T)
    f["K06"] = cr["crisis"] != "急落"                       # normal technical judgement is switched off during a sharp fall
    f["K06_side"] = cr["block"] != sg
    v["k06"] = dict(state=cr["crisis"], fall=round(float(cr["fall_atr"]), 2), rise=round(float(cr["rise_atr"]), 2), atr=round(100 * float(cr["atr"]), 1))

    # ---- stop / target (K52-K57) ----
    edge = L - Z
    stop_s = min(ret, edge)
    if r["type"] == "pattern":
        stop_s = min(stop_s, sg * (r["end"] if r["kind"] == "hs" else r["deep"]))       # K53: right shoulder / the bottoms
    stop_s -= spread + BUF
    recent = float(sg * hi[peak])
    target, tname = recent, "抜けた後の" + ("高値" if sg > 0 else "安値")
    if r["type"] == "pattern":
        target, tname = sg * (L + r["height"]), "型の高さぶん"
        nh = c.n_at("H1", T)
        px = c.arr["H1"][1 if sg > 0 else 2]
        for j in sorted(c.hpiv[0 if sg > 0 else 1], reverse=True):
            if j + 5 < nh and j > nh - 240 and sg * (px[j] - e) > 0:
                if sg * px[j] < sg * target: target, tname = float(px[j]), "直近の1時間足の" + ("山" if sg > 0 else "谷")   # owner Q7
                break
    stop = sg * stop_s; risk = sg * e - stop_s
    rr = float(sg * (target - e) / risk) if risk > 0 else 0.0
    f["K56"] = rr >= 2.0 - 1e-9
    v.update(entry=round(e, 3), stop=round(stop, 3), target=round(float(target), 3), tname=tname, rr=round(rr, 2),
             stop_pips=round(100 * risk, 1), t_pips=round(100 * sg * (target - e), 1), spread=round(100 * spread, 1),
             dist=round(100 * sg * (e - r["line"]), 1))

    # ---- K10 wall ahead ----
    ahead = [q for q in c.swinglevels(T) if sg * (q[0] - e) > 0]
    lvl = min(ahead, key=lambda q: sg * q[0]) if ahead else None
    rn = float(np.floor(e) + 1 if sg > 0 else np.ceil(e) - 1)
    rh = float(np.floor(e * 2) / 2 + .5 if sg > 0 else np.ceil(e * 2) / 2 - .5)
    atr = {q: float(c.X["atr"][q][c.n_at(q, T) - 1]) for q in ("H1", "H4", "D")}
    dl = None if lvl is None else sg * (lvl[0] - e)
    near = lambda A, rnd: min(sg * (rnd - e), 9e9 if dl is None else dl)
    for key, A, rnd in (("K10", atr["H1"], rn), ("K10_h4", atr["H4"], rn), ("K10_d", atr["D"], rn), ("K10_half", atr["H1"], rh)):
        f[key] = bool(near(A, rnd) > 3 * A)
    v["k10"] = dict(level=None if lvl is None else (round(lvl[0], 3), lvl[1]), round=rn, atr_h1=round(100 * atr["H1"], 1),
                    lvl_atr=None if dl is None else round(dl / atr["H1"], 2), rn_atr=round(sg * (rn - e) / atr["H1"], 2))

    # ---- zones of the higher timeframe (K09 / K40) ----
    A4 = atr["H4"]; tol = .25 * A4
    zones, tl = zones_at(c, T, k, sg, dtf)
    pz = v["pb"]
    reached = [z for z in zones if z[0] - tol <= pz <= z[1] + tol]
    f["K09"] = bool(reached)
    v["k09"] = dict(reached=[(round(z[0], 3), round(z[1], 3), z[2]) for z in reached][:4], n=len(zones))

    # ---- K25 converging / K45 squeeze / indicators ----
    cv = c.converge(dtf, T)
    f["K25"] = cv["value"] != "yes"
    v["k25"] = dict(inside=cv["value"], pts=cv.get("pts"))
    trig = TRIG[size]
    ind = c.ind(trig, T, sg)
    f["K45"] = ind["state"] != "スクイーズ"
    k45 = ind["k45"]
    v["k45"] = dict(tf=trig, state=ind["state"], value=k45["value"], rsi=k45["n"]["RSI"], macd=k45["n"]["MACD"], sig=k45["n"]["シグナル"],
                    bb=k45["n"]["ボリンジャー"], votes=k45["n"]["MACDの3点"], osc=k45["n"]["オシレーターの軸"], ma=ind["ma"])

    # ---- candles (K40 / K41 / K42) ----
    c5, c15 = c.cand("M5", T), c.cand("M15", T)

    def rev(q, s):
        wick, other = (q["lw"], q["uw"]) if s > 0 else (q["uw"], q["lw"])
        one_side = wick > q["body"] and wick >= .5 and not (other > q["body"] and other >= .5)   # K41: ONE side clearly longer
        return bool(items.reversal_candle(q, s) or one_side)

    hits = []
    for tfn, q in (("5分足", c5), ("15分足", c15)):
        if not rev(q, sg): continue
        for z in zones:
            if q["l"] <= z[1] + tol and q["h"] >= z[0] - tol:
                hits.append((tfn, "/".join(q["names"]), z[2])); break
    f["K40"] = bool(hits)
    f["K40_nozone"] = rev(c5, sg) or rev(c15, sg)
    v["k40"] = dict(c5=c5["names"], c15=c15["names"], hits=hits[:2], body5=round(c5["body"], 2))
    A5 = d.a[i:k + 1]; body = sg * (d.c[i:k + 1] - d.o[i:k + 1])
    wick_against = (hi[i:k + 1] - np.maximum(cl[i:k + 1], op[i:k + 1]))
    conf = (body >= A5 - 1e-9) & ~(wick_against > body)
    f["K42"] = bool(conf.any())
    f["K42_sign"] = bool(items.confirm(c5, sg))
    v["k42"] = dict(bar=None if not conf.any() else str(pd.Timestamp(d.end["M5"][i + int(np.argmax(conf))]) + JST)[:16],
                    best=round(float((body / A5).max()), 2))

    # ---- K23 / K24 / K27 / K28 / K36 ----
    tc, breaks = touches(c, r)
    n4 = c.n_at("H4", T)
    hp = c.m(("hp", n4), lambda: [p for p, _ in upper.pivots_k(c.bars_("H4", n4, 600), 2)])
    f1 = any(abs(p - r["line"]) <= .25 * A4 for p in hp)
    f2 = len(tc) >= 3
    f3 = abs(r["line"] - round(r["line"])) <= .20 + 1e-9
    f4 = breaks < 3
    f["K23"] = bool(f1 and f2 and f3 and f4); f["K23_round_free"] = bool(f1 and f2 and f4); f["K23_grade"] = True
    ttf = r["line_tf"] if r["line_tf"] != "M5" else "M15"
    v["k23"] = dict(f1=f1, f2=f2, f3=bool(f3), f4=f4, touches=len(tc), breaks=breaks, times=[str(c.X[ttf].t.iat[j]) for j in tc][-6:])
    f["K24"] = bool(retest)
    htf = sides[KTF[size]][2]

    def k27():
        x = c.X["M5"].iloc[max(0, i - 299):i + 2].reset_index(drop=True)
        return items.k27(x, sg, r["line"], 0)["n"]
    n27 = c.m(("k27", sg, r["line"], i), k27)
    one = bool(n27.get("印1_ためこみ", False))
    f["K27"] = bool(one and htf == sg)                      # sign 3 (stops beyond): the line is itself a swing point
    v["k27"] = dict(build=one, htf=htf == sg, stops=True, gap=n27.get("線までATR"), far=n27.get("線から一番離れたATR"))
    f["K28"] = bool(r["k28"])
    v["k28"] = dict(atr=round(float(sg * (d.c[i] - r["line"]) / d.a[i]), 2), next=bool(sg * (d.c[i + 1] - d.c[i]) > 0))

    # ---- K33 / K34 / patterns near / K43 ----
    f["K33"] = True if r["type"] == "flip" else bool(r["k28"])
    f["K34"] = True if r["type"] == "flip" or r["kind"] == "hs" else bool(r["diff"] <= .5 + 1e-9)
    A1 = atr["H1"]
    same, opp = None, None
    for p in pats:
        if not (p["k28"] and k - 96 <= p["brk"] <= k - 1 and abs(p["line"] - r["line"]) <= .5 * A1): continue
        if p["kind"] == "double" and p["diff"] > .5: continue
        if p["sg"] == sg: same = p
        else: opp = p
    if r["type"] == "pattern": same = r if (r["k28"] and f["K34"]) else None
    if retest:
        depth_line = float((L - lo[i + 1:k + 1].min()) / a5)
        depth_pull = float((hi[peak] - ret) / a5) if peak < k else 0.0
        in_zone = lo[i + 1:k + 1] <= L + Z
        away = np.r_[False, in_zone]
        returns = int((~away[:-1] & away[1:]).sum())
        f["K43"] = bool(.3 - 1e-9 <= depth_pull <= 1.0 + 1e-9 and 1 <= returns <= 2)
        f["K43_line"] = bool(.3 - 1e-9 <= depth_line <= 1.0 + 1e-9 and 1 <= returns <= 2)
        v["k43"] = dict(strategy="retest", depth=round(depth_pull, 2), below=round(depth_line, 2), returns=returns, atr=round(100 * a5, 1))
    else:
        f["K43"] = f["K43_line"] = True
        v["k43"] = dict(strategy="breakout", depth=None, below=None, returns=0, atr=round(100 * a5, 1))

    # ---- K29 / K31 / K36 / K30 three axes ----
    axA = False; band = None
    if F is not None and depth is not None:
        rng = F - S; u, w = sorted((F - .5 * rng, F - .618 * rng)); band = (round(u, 3), round(w, 3))
        gap = max(u - r["line"], r["line"] - w, 0)
        axA = bool(.5 - 1e-9 <= depth <= .618 + 1e-9 and gap <= .5 * A1)
    axB = same is not None
    strong = bool((body[:2] >= A5[:2] - 1e-9).any())
    axC = bool(len(tc) >= 2 and strong and retest)
    n_ax = int(axA) + int(axB) + int(axC)
    f["K30"] = n_ax >= 2
    f["K30_weakbreak"] = int(axA) + int(axB) + int(bool(len(tc) >= 2 and retest)) >= 2
    v["k30"] = dict(A=axA, B=axB, C=axC, n=n_ax, band=band, strong=strong,
                    pat=None if same is None else dict(kind=same["kind"], line=same["line"], brk=str(pd.Timestamp(d.end["M5"][same["brk"]]) + JST)[:16]))

    # ---- K47 / K48 / K49 / K50 ----
    opp_tl = None
    for tf in dict.fromkeys((dtf, "H4")):
        q = c.tlines(tf, T)[-sg]["line"]
        if q and sg * (q["now"] - e) > 0 and sg * (target - q["now"]) > 0: opp_tl = (round(q["now"], 3), tf)
    sup_tl = any(c.tlines(tf, T)[sg]["line"] for tf in dict.fromkeys((dtf, "H4")))
    opp_c = any(items.confirm(q_, -sg) or q_["pin"] == -sg or q_["engulf"] == -sg for q_ in (c5, c15))
    funda = items.k01(Tt, sg, c.macro)
    O, X_, U = "○", "×", "？"
    eight = dict(上位足=O if htf == sg else X_ if (sides["D"][0] == -sg or sides["H4"][0] == -sg) else U,
                 ダウ=O if stated[2] == sg else X_ if stated[0] == -sg or stated[1]["state"] == -sg else U,
                 支え抵抗=X_ if opp_tl else O if f["K09"] else U,
                 型=X_ if opp is not None else O if same is not None else U,
                 ローソク=X_ if opp_c else O if f["K40_nozone"] else U,
                 指標={"yes": O, "no": X_, "unknown": U}[k45["value"]],
                 金利={"yes": O, "no": X_, "unknown": U}[funda["value"]],
                 壁=O if f["K10"] else X_)
    f["K48"] = X_ not in eight.values()
    v["k47"] = eight; v["opp_tl"] = opp_tl
    v["k01"] = dict(gap=funda["n"].get("金利差"), ch=funda["n"].get("金利差20日変化"), fomc=funda["n"].get("米中銀_直近FOMC"), spx=funda["n"].get("SP500の20日変化%"),
                    value=funda["value"])
    pa = bool(f["K40_nozone"] or axC)
    five = dict(ダウ=O if stated[2] == sg else U, ライン=O if (f["K09"] or sup_tl) else U,
                平均線=U if ind["ma"] is None else O if ind["ma"] else X_,
                オシレーター=U if v["k45"]["osc"] is None else O if v["k45"]["osc"] else X_, 値動き=O if pa else X_)
    n5 = sum(m == O for m in five.values())
    f["K49"] = n5 >= 3
    v["k49"] = dict(axes=five, n=n5)
    squeeze = ind["state"] == "スクイーズ"
    walk_against = v["k45"]["bb"] == ("下へバンドウォーク" if sg > 0 else "上へバンドウォーク")
    six = dict(q1=O if stated[2] == sg else X_, q2=O, q3=O if (htf == sg and sides["H4" if size == "BIG" else "H1"][2] == sg) else X_,
               q4=U if ind["ma"] is None or squeeze else O if ind["ma"] and not walk_against else X_,
               q5=O if pa else X_, q6=O if sg * (e - stop) > 0 else X_)
    f["K50"] = all(six[q] == O for q in ("q1", "q2", "q3", "q5", "q6"))
    f["K50_q3_unknown"] = all(six[q] == O for q in ("q1", "q2", "q5", "q6")) and sides[KTF[size]][0] != -sg
    v["k50"] = six
    v["tl"] = {tf: {str(s): (None if tl[tf][s]["line"] is None else dict(now=round(tl[tf][s]["line"]["now"], 3), N=tl[tf][s]["line"]["N"],
                                                                        touches=len(tl[tf][s]["line"]["touches"])))
                             | {} if False else (None if tl[tf][s]["line"] is None else dict(now=round(tl[tf][s]["line"]["now"], 3), N=tl[tf][s]["line"]["N"],
                                                                                             touches=len(tl[tf][s]["line"]["touches"]))) for s in (1, -1)} for tf in tl}
    v["k20"] = {tf: dict(owner=tl[tf][1]["owner"] + tl[tf][-1]["owner"], kept=tl[tf][1]["kept"] + tl[tf][-1]["kept"]) for tf in tl}
    return km, f, v


def row_of(c, size, r, k, retest, out):
    km, f, v = out; d = c.d
    t = pd.Timestamp(d.t[km])
    o = dict(size=size, cid=r["cid"], type=r["type"], kind=r["kind"], line_tf=r["line_tf"], sg=r["sg"], line=r["line"], q=r["q"], brk=r["brk"], k=int(k),
             retest=int(retest), time_utc=str(t)[:19], time_jst=str(t + JST)[:16])
    o.update({q: int(bool(x)) for q, x in f.items()})
    o.update(entry=v["entry"], stop=v["stop"], target=v["target"], rr=v["rr"], stop_pips=v["stop_pips"], naxes=v["k30"]["n"], depth=v["depth"],
             info=json.dumps(v, ensure_ascii=False, default=lambda z: z.item() if hasattr(z, "item") else str(z)))
    return o


def candidates(c, lo_i, hi_i, flips=None):
    """all lines / shapes whose break bar lies in [lo_i, hi_i); patterns are also searched a day earlier for axis B."""
    flips = flips if flips is not None else flip_cands(c, "H1") + flip_cands(c, "M15")
    pats = pattern_cands(c, max(0, lo_i - 400), min(hi_i + LIFE, c.d.n))
    mine = [r for r in flips if lo_i <= r["brk"] < hi_i] + [p for p in pats if lo_i <= p["brk"] < hi_i]
    return mine, pats


def sizes_of(r):
    for size in ("BIG", "SMALL"):
        if r["type"] == "flip":
            if r["line_tf"] in LINES[size]: yield size
        elif 100 * r["height"] >= MIN_H[size] - 1e-9: yield size


def scan_month(c, m, flips):
    d = c.d
    lo_i = int(np.searchsorted(d.end["M5"], MONTHS[m].to_datetime64(), "left"))
    hi_i = int(np.searchsorted(d.end["M5"], MONTHS[m + 1].to_datetime64(), "left"))
    mine, pats = candidates(c, lo_i, hi_i, flips)
    rows = []
    for r in mine:
        M = moments(c, r)
        for size in sizes_of(r):
            for k, retest in M:
                out = evaluate(c, size, r, k, retest, pats)
                if out: rows.append(row_of(c, size, r, k, retest, out))
    return rows


def load():
    m1 = gen.load_m1()
    assert m1.t.max() < pd.Timestamp("2024-02-01") and m1.t.min() >= pd.Timestamp("2022-02-11")
    return m1


def load_all():
    m1 = load()
    return m1, C(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))


def read_moments(cols=None):
    fs = sorted((HERE / "tables/chunks").glob("mom_*.csv"))
    return pd.concat([pd.read_csv(f, usecols=cols) for f in fs], ignore_index=True)


FLAGS = PRE + ORDER


def entries_of(A, subst=None, drop=None):
    """-> one row per entered line (first moment passing every gate), then one per (size, side, minute)."""
    use = [g for g in FLAGS if g != drop]
    cols = [(subst or {}).get(g, g) for g in use]
    E = A[A[cols].all(axis=1)].sort_values(["time_utc", "line_tf", "brk"])
    E = E.drop_duplicates(["size", "cid"]).drop_duplicates(["size", "sg", "time_utc"])
    return E


def nearest(A, n):
    P = A[(A.retest == 1) & A.A_time.astype(bool) & A.A_geo.astype(bool)]
    P = P.assign(fail=len(FLAGS) - P[FLAGS].astype(int).sum(axis=1), tie=np.random.default_rng(SEED).random(len(P)))
    P = P.sort_values(["fail", "tie"]).drop_duplicates("cid").drop_duplicates(["sg", "time_utc"])
    return P.head(n).drop(columns=["tie"])


def pick20(A):
    """the fixed 20 for the cut check: all entries, filled with the closest misses."""
    E = entries_of(A)
    E = E.iloc[:20] if len(E) <= 20 else E.sample(20, random_state=SEED)
    if len(E) < 20:                                              # closest misses: fewest gates failed, ties by seed
        E = pd.concat([E, nearest(A, 20 - len(E))])
    return E.reset_index(drop=True)


def cut(m1, A, a, b):
    E = pick20(A); rows = []
    for n in range(a, min(b, len(E))):
        q = E.iloc[n]
        t = pd.Timestamp(q.time_utc); end = t + pd.Timedelta("1min")
        part = m1[m1.t < end].reset_index(drop=True)
        c = C(part, end); d = c.d
        lo_i = max(0, int(q.brk) - 1); hi_i = int(q.brk) + 1
        flips = [] if q.type == "pattern" else flip_cands(c, q.line_tf)
        mine, pats = candidates(c, lo_i, hi_i, flips)
        same = [r for r in mine if r["cid"] == q.cid]
        got = None
        if same:
            out = evaluate(c, q["size"], same[0], int(q.k), bool(q.retest), pats)
            if out: got = row_of(c, q["size"], same[0], int(q.k), bool(q.retest), out)
        diff = ["not rebuilt"] if got is None else [key for key in FLAGS + list(ALT) + ["entry", "stop", "target", "rr", "time_utc"] if got[key] != q[key]] + \
            ([] if json.loads(got["info"]) == json.loads(q["info"]) else ["info"])
        rows.append(dict(n=n, size=q["size"], cid=q.cid, time_jst=q.time_jst, rows_left=len(part), identical=not diff, differs=";".join(diff)))
        print(n, q["size"], q.cid, not diff, diff, flush=True)
    pd.DataFrame(rows).to_csv(HERE / f"tables/cut_{a:02d}.csv", index=False)


def main(argv):
    if argv[0] == "scan":
        m1, c = load_all()
        flips = flip_cands(c, "H1") + flip_cands(c, "M15")
        for m in range(int(argv[1]), int(argv[2])):
            rows = scan_month(c, m, flips)
            pd.DataFrame(rows).to_csv(HERE / f"tables/chunks/mom_{m:02d}.csv", index=False)
            print(MONTHS[m].strftime("%Y-%m"), len(rows), flush=True)
    elif argv[0] == "cut":
        cut(load(), read_moments(), int(argv[1]), int(argv[2]))


if __name__ == "__main__":
    main(sys.argv[1:])
