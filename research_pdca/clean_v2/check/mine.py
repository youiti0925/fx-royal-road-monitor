"""Independent clean v2 from PLAN.md text. No data >= 2024-02-01 is read into memory."""
import gzip, io
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]
CUT = pd.Timestamp("2024-02-01"); Y1 = pd.Timestamp("2022-02-11"); Y2 = pd.Timestamp("2023-02-01")
PIP = .01
KEY_E = [False]
MID_LOWBAR = [False]
X1_END_ONLY = [False]

def load():
    parts = []
    for y in (2022, 2023, 2024):
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            lines = [f.readline()]
            for ln in f:
                if (int(ln[6:10]), int(ln[:2])) >= (2024, 2): break
                lines.append(ln)
        parts.append(pd.read_csv(io.StringIO("".join(lines))))
    m = pd.concat(parts)
    m["t"] = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    m = m.sort_values("t").reset_index(drop=True)
    assert m.t.max() < CUT
    return m

def bars(m, tf):
    ny_t = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    if tf in ("H4", "D"):
        shifted = ny_t + pd.Timedelta("7h"); dur = pd.Timedelta("4h" if tf == "H4" else "24h")
    else:
        shifted = m.t; dur = pd.Timedelta("1h" if tf == "H1" else "15min")
    key = shifted.dt.floor(dur)
    g = m.assign(k=key.values, fri=((ny_t.dt.dayofweek == 4) & (ny_t.dt.hour == 17) & (ny_t.dt.minute == 0)).values) \
         .groupby("k").agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"),
                           n=("BidOpen", "size"), fri=("fri", "max"))
    if tf in ("H4", "D"): g = g[~((g.n == 1) & g.fri)]
    s, e = pd.DatetimeIndex(g.index), pd.DatetimeIndex(g.index) + dur
    if tf in ("H4", "D"):
        def utc(x): return (x - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        s, e = utc(s), utc(e)
    return dict(o=g.o.values, h=g.h.values, l=g.l.values, c=g.c.values, start=s.values.astype("datetime64[ns]"), end=e.values.astype("datetime64[ns]"))

def mirror(b, s):
    return b if s > 0 else dict(b, o=-b["o"], h=-b["l"], l=-b["h"], c=-b["c"])

def swings(x, high=True, k=5):
    v = x if high else -x
    return [p for p in range(k, len(v) - k) if v[p] > v[p-k:p].max() and v[p] >= v[p+1:p+k+1].max()]

def direction(b):
    """state per closed bar, index of running extreme, low of the preceding down leg, confirmed lows"""
    h, l, c = b["h"], b["l"], b["c"]; n = len(c)
    SH, SL = swings(h, True), swings(l, False)
    st = np.zeros(n, int); top = np.full(n, -1); dlow = np.full(n, -1)
    s = 0; ext = 0; last_down_low = -1; ih = il = 0
    for i in range(n):
        while ih < len(SH) and SH[ih] + 5 <= i: ih += 1
        while il < len(SL) and SL[il] + 5 <= i: il += 1
        H, L = SH[:ih], SL[:il]
        if s == 0:
            if H and c[i] > h[H[-1]]: s, ext = 1, i
            elif L and c[i] < l[L[-1]]: s, ext = -1, i
        elif s == 1:
            if h[i] > h[ext]: ext = i
            q = next((q for q in reversed(L) if q < ext), None)
            if q is not None and c[i] < l[q]: s, ext = -1, ext + int(np.argmin(l[ext:i+1]))
        else:
            if l[i] < l[ext]: ext = i
            q = next((q for q in reversed(H) if q < ext), None)
            if q is not None and c[i] > h[q]:
                last_down_low = ext; s, ext = 1, ext + int(np.argmax(h[ext:i+1]))
        st[i] = s
        if s == 1: top[i], dlow[i] = ext, last_down_low
    return st, top, dlow, SL

class Data:
    def __init__(self, m):
        self.m = m
        self.B = {tf: bars(m, tf) for tf in ("M15", "H1", "H4", "D")}
        self.t = m.t.values.astype("datetime64[ns]")
        self.bid = [m["Bid"+k].values.astype(float) for k in ("Open", "High", "Low", "Close")]
        self.ask = [np.maximum(m["Ask"+k].values.astype(float), b + .4*PIP) for k, b in zip(("Open", "High", "Low", "Close"), self.bid)]
        b = self.B["M15"]; pc = np.r_[b["c"][0], b["c"][:-1]]
        tr = np.maximum(b["h"], pc) - np.minimum(b["l"], pc)
        a = np.full(len(tr), np.nan); a[13] = tr[:14].mean()
        for i in range(14, len(tr)): a[i] = a[i-1] + (tr[i] - a[i-1]) / 14
        self.atr = a
        self.M15SW = {s: swings(mirror(b, s)["h"], True) for s in (1, -1)}
        self.DIR = {(tf, s): direction(mirror(self.B[tf], s)) for tf in ("H1", "H4", "D") for s in (1, -1)}

    def fill(self, T, s):
        i = int(np.searchsorted(self.t, T + np.timedelta64(1, "m")))
        if i >= len(self.t): return None, None
        return i, (self.ask[0][i] if s > 0 else self.bid[0][i])

def visits(D, tf, s, close_incl=False):
    b, w = mirror(D.B["M15"], s), mirror(D.B[tf], s)
    st, top, dlow, SL = D.DIR[(tf, s)]
    n = len(b["c"])
    J = {f: np.searchsorted(D.B[f]["end"], b["end"], side="right") - 1 for f in ("H1", "H4", "D")}
    allup = np.ones(n, bool)
    for f in {tf, "H4", "D"}:
        allup &= (J[f] >= 0) & (D.DIR[(f, s)][0][np.clip(J[f], 0, None)] == 1)
    wstart_i = np.searchsorted(b["start"], w["start"])      # first M15 of each wave bar
    h, l, c, o = b["h"], b["l"], b["c"], b["o"]
    wbar = np.searchsorted(w["start"], b["start"], side="right") - 1
    out = []; used = set(); cur = None; vis = None
    SLa = np.array(SL)
    cache = {}
    for u in range(n):
        j = J[tf][u]
        wave = None
        if j >= 0 and st[j] == 1:
            if j not in cache:
                first_form = int(np.searchsorted(b["start"], w["end"][j]))
                cache = {j: first_form}
            ff = cache[j]
            formh = h[ff:u+1].max() if u >= ff else -np.inf
            conf = SLa[:np.searchsorted(SLa, j - 5, side="right")]
            if formh > w["h"][top[j]]:
                q = int(conf[-1]) if len(conf) else None
            else:
                pre = conf[conf < top[j]]
                q = int(pre[-1]) if len(pre) else None
            if q is not None and (dlow[j] < 0 or q >= dlow[j]):
                x = wstart_i[q]
                e = x + int(np.argmax(h[x:u+1]))
                if h[e] > w["l"][q]: wave = (q, e)
        if wave != cur:
            # leaving a pullback that had a visit / was discarded: it is already in `used`
            cur = wave; vis = None
        if wave is None: continue
        q, e = wave
        key = e if KEY_E[0] else (q, e)
        a, z = w["l"][q], h[e]
        if u <= e: continue
        if vis is None and key in used: continue
        # dead: low below start after the start bar, or wave-bar close beyond 78.6% since the end bar
        after = wstart_i[q+1] if q+1 < len(wstart_i) else n
        lvl = z - .786*(z-a)
        first_w = wbar[e] + (0 if close_incl else 1)
        dead = (u >= after and l[after:u+1].min() < a) or (j >= first_w and w["c"][first_w:j+1].min() < lvl)
        if dead:
            used.add(key); vis = None; continue
        if vis is None:
            if l[u] <= z - .5*(z-a):
                used.add(key)
                if allup[u]:
                    vis = dict(tf=tf, s=s, a=a, z=z, q=q, e=e, start=b["end"][u], end=b["end"][u], touch=u, bars=[])
                    out.append(vis)
            continue
        vis["end"] = b["end"][u]
        vis["bars"].append((u, bool(allup[u]), bool(c[u] > o[u] and c[u] > c[u-1])))
    return out

def levels(D, v, u):
    """entry data for signal bar u of visit v; None if invalid"""
    s = v["s"]; b = D.B["M15"]; T = b["end"][u]
    C = s * b["c"][u]; a, z = v["a"], v["z"]
    k = int(np.searchsorted(D.t, T)) - 1
    spr = D.ask[3][k] - D.bid[3][k]
    stop = a - spr - PIP
    if C <= stop or C >= z: return None
    i, px = D.fill(T, s)
    if i is None or not (stop < s*px < z): return None
    atr = D.atr[u]
    L = z - .786*(z-a) - .5*atr
    x0 = (C - 1.5*(C-L), C + .2*(z-C)) if C > L else None
    # nearest confirmed M15 swing high strictly inside (C, z), between wave start and signal
    mh = mirror(b, s)["h"]
    wfirst = int(np.searchsorted(b["start"], D.B[v["tf"]]["start"][v["q"]]))
    if MID_LOWBAR[0]:
        ml = mirror(b, s)["l"]; wfirst = int(np.flatnonzero(ml[:u+1] <= a + 1e-9)[-1])
    cand = [mh[p] for p in D.M15SW[s] if wfirst <= p <= u-5 and C < mh[p] < z]
    return dict(T=T, u=u, s=s, i=i, px=px, C=C, a=a, z=z, stopX=stop, x0=x0, mid=min(cand) if cand else z)

def walk(D, s, i, stop, target, fill_only_bonus=False):
    """real prices. returns (exit index, exit price, result)"""
    out = D.bid if s > 0 else D.ask
    n = len(D.t); a = i; step = 3000
    while a < n:
        bb = min(n, a+step)
        o, h, l = out[0][a:bb], out[1][a:bb], out[2][a:bb]
        hs = l <= stop+1e-9 if s > 0 else h >= stop-1e-9
        ht = h >= target-1e-9 if s > 0 else l <= target+1e-9
        any_ = hs | ht
        if any_.any():
            k = int(np.argmax(any_)); K = a+k
            if hs[k]:
                gap = o[k] <= stop if s > 0 else o[k] >= stop
                return K, (o[k] if gap else stop), "stop"
            gapt = o[k] >= target if s > 0 else o[k] <= target
            if gapt and (not fill_only_bonus or K == i): return K, o[k], "target"
            return K, target, "target"
        a = bb; step *= 3
    return n-1, out[3][n-1], "open"

def trade(D, e, X, cost=.5, bonus=False):
    s = e["s"]; i = e["i"]; px = e["px"]
    if X == "X0":
        if e["x0"] is None: return None
        st, tg = e["x0"]; legs = [(1., st, tg)]
    elif X == "X1":
        st = e["stopX"]; legs = [(.5, st, e["mid"]), (.5, st, e["z"])]
    else:
        st = e["stopX"]; legs = [(1., st, e["z"])]
    for _, st_, tg_ in (legs[-1:] if X1_END_ONLY[0] else legs):
        if not (st_ < s*px < tg_): return None
    pips = 0; L = []
    for wgt, st_, tg_ in legs:
        K, ex, res = walk(D, s, i, s*st_, s*tg_, bonus)
        p = s*(ex-px)/PIP; pips += wgt*p; L.append((wgt, K, p))
    return dict(s=s, i=i, px=px, T=e["T"], pips=pips - cost, legs=L, K=max(x[1] for x in L),
                R=(pips-cost)/(abs(px - s*legs[0][1])/PIP))

def year(T):
    T = pd.Timestamp(T)
    return 1 if Y1 <= T < Y2 else (2 if Y2 <= T < CUT else 0)

def base(D, X_fill=True, close_incl=False):
    V = [v for tf in ("H4", "H1") for s in (1, -1) for v in visits(D, tf, s, close_incl)]
    cands = []
    for v in V:
        for u, up, trig in v["bars"]:
            if up and trig:
                e = levels(D, v, u)
                if e:
                    cands.append((v, e)); break
    kept = []
    for y in (1, 2):
        z = [x for x in cands if year(x[1]["T"]) == y]
        z.sort(key=lambda x: (x[1]["T"], 0 if x[0]["tf"] == "H4" else 1))
        last = {}
        for v, e in z:
            s = v["s"]
            if s not in last or v["start"] > last[s]:
                kept.append((v, e)); last[s] = v["end"]
            else:
                last[s] = max(last[s], v["end"])
    return V, kept
