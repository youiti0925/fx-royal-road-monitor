"""EXPERIMENT (実験; no study_gate.py). ../PREREG_v6.md: the v5 generator for any (leg, pattern) timeframe pair."""
from td2 import *

SCALES = dict(D=dict(L="D", P="H1", fresh=10, days=20, filt=None), B=dict(L="H4", P="M15", fresh=60, days=10, filt="D"),
              S=dict(L="H1", P="M5", fresh=60, days=3, filt="H4"))


def m5_bars(m5):
    d = {k: m5["Bid" + n].values.astype(float) for k, n in zip("ohlc", ("Open", "High", "Low", "Close"))}
    d["start"] = m5.t.values.astype("datetime64[ns]"); d["end"] = d["start"] + np.timedelta64(5, "m")
    pc = np.r_[d["c"][0], d["c"][:-1]]
    tr = np.maximum(d["h"], pc) - np.minimum(d["l"], pc)
    a = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values.copy(); a[:13] = np.nan
    d["a"] = a
    return d


def build(m5, sc):
    """bars (mirrored per side), zigzags, legs, filter series for one scale."""
    c = SCALES[sc]
    B = {tf: m5_bars(m5) if tf == "M5" else own.bars(m5, tf) for tf in {c["L"], c["P"], c["filt"] or c["L"]}}
    W = dict(sc=sc, cfg=c, B=B)
    for s in (1, -1):
        L, P = own.mirror(B[c["L"]], s), own.mirror(B[c["P"]], s)
        z3 = [(b, cf) for k, b, cf in zigzag(P, 3.0) if k == -1]
        W[s] = dict(L=L, P=P, zl=zigzag(L, 3.0), pb=np.array([b for b, _ in z3]), pc=np.array([q for _, q in z3]),
                    dix=np.searchsorted(L["start"], P["start"], side="right") - 1)
    if c["filt"]:
        F = B[c["filt"]]
        sw = zigzag(F, 3.0)
        W["f"] = (F["end"], F["c"], pd.Series(F["c"]).rolling(20).mean().values, F["end"][[q for _, _, q in sw]], np.array([k for k, _, _ in sw]))
    W["legs"] = legs6(W)
    return W


def trend(W, T):
    """+1 / -1 / 0 at decision times T (array)."""
    end, c, ma, swend, kind = W["f"]
    j = np.searchsorted(end, T, side="right") - 1
    q = np.searchsorted(swend, T, side="right") - 1
    k = np.where(q >= 0, kind[np.maximum(q, 0)], 0) if len(kind) else np.zeros(len(q), int)
    up = (j >= 0) & (c[j] > ma[j]) & (k == 1)
    dn = (j >= 0) & (c[j] < ma[j]) & (k == -1)
    return up.astype(int) - dn.astype(int)


def legs6(W):
    legs = []
    for s in (1, -1):
        L, P, z = W[s]["L"], W[s]["P"], W[s]["zl"]
        for (k0, i0, _), (k1, i1, c) in zip(z, z[1:]):
            if not (k0 == -1 and k1 == 1): continue
            H, Lo = L["h"][i1], L["l"][i0]
            if H < L["h"][max(0, c - 59):c + 1].max(): continue
            x, y = np.searchsorted(P["start"], L["start"][i1]), np.searchsorted(P["start"], L["end"][i1])
            legs.append(dict(s=s, L=Lo, H=H, iL=i0, iH=i1, conf=L["end"][c], topbar=int(x + np.argmax(P["h"][x:y]))))
    legs.sort(key=lambda g: g["conf"])
    for n, g in enumerate(legs):
        L, P = W[g["s"]]["L"], W[g["s"]]["P"]
        t0 = g["topbar"] + 1
        rng = g["H"] - g["L"]
        g["f382"], g["f618"], g["f786"] = (g["H"] - r * rng for r in (0.382, 0.618, 0.786))
        N = len(P["c"])
        end = N
        over = P["h"][t0:] > g["H"]
        if over.any(): end = t0 + int(np.argmax(over))
        bad = L["c"][g["iH"] + 1:] < g["f786"]
        if bad.any(): end = min(end, int(np.searchsorted(P["end"], L["end"][g["iH"] + 1 + int(np.argmax(bad))], side="left")))
        if n + 1 < len(legs): end = min(end, int(np.searchsorted(P["end"], legs[n + 1]["conf"], side="left")))
        g["from"] = int(np.searchsorted(P["end"], g["conf"], side="left"))
        g["end"], g["id"] = end, n
        z = P["l"][t0:end + 1] <= g["f382"]
        g["zone"] = t0 + int(np.argmax(z)) if z.any() else None
    return legs


def generate6(W, body, F=None, crash_on=True):
    """same rules as td5.generate5, incremental."""
    F = {} if F is None else F
    fresh = W["cfg"]["fresh"]
    sig = []

    def add(k, n=1): F[k] = F.get(k, 0) + n
    F["legs (both sides)"] = len(W["legs"])
    crashbar = {}
    for s in (1, -1):
        L = W[s]["L"]
        x = np.zeros(len(L["c"]), bool)
        x[1:] = L["h"][1:] - L["l"][1:] >= 2.5 * L["a"][:-1]
        crashbar[s] = np.r_[0, np.cumsum(x)]
    for g in W["legs"]:
        s, n_ = g["s"], g["id"]
        Q = W[s]; L, P, dix, pb, pc = Q["L"], Q["P"], Q["dix"], Q["pb"], Q["pc"]
        o, h, l, c, a = (P[k] for k in "ohlca")
        N = len(c)
        if g["from"] >= g["end"] or g["zone"] is None or g["zone"] >= g["end"]: continue
        add("legs active and zone reached")
        broken, two, five, pat, late, crashed = set(), set(), set(), set(), set(), False
        t0, iH, cb = g["topbar"] + 1, g["iH"], crashbar[s]
        i0 = max(g["zone"], g["from"])
        first = t0 + int(np.argmin(l[t0:i0 + 1]))
        cur = None; hi = lo = 0.0
        for i in range(i0, g["end"]):
            if l[i] < l[first]: first = i
            d0, d1 = dix[first], dix[i]
            if d1 != cur:
                cur = d1; q = int(np.searchsorted(dix, d1)); hi, lo = h[q:i + 1].max(), l[q:i + 1].min()
            else:
                hi, lo = max(hi, h[i]), min(lo, l[i])
            top = min(d0, d1 - 1)
            crash = (top > iH and cb[top + 1] - cb[iH + 1] > 0) or (d0 == d1 and d1 > iH and hi - lo >= 2.5 * L["a"][d1 - 1])
            if crash and crash_on:
                if not crashed: crashed = True; add("legs stopped by the crash rule")
                continue
            x, y = np.searchsorted(pb, first, side="right"), np.searchsorted(pc, i, side="right")
            if y <= x: continue
            band, floor = l[first] + 0.5 * L["a"][d0 - 1], l[first]
            run = [first] + [int(b) for b in pb[x:y] if l[b] <= band and l[b] >= floor - 0.5 * a[b]]
            if len(run) < 2: continue
            nb = run[0] + int(np.argmax(h[run[0]:run[-1] + 1])); neck = h[nb]
            height = neck - l[run].min()
            if nb not in two: two.add(nb); add("necklines with 2+ lows in the band")
            if len(run) > 4:
                if nb not in five: five.add(nb); add("necklines skipped: 5+ lows (range)")
                continue
            if height < 3.0 * a[i]: continue
            if nb not in pat: pat.add(nb); add("patterns (2-4 lows, height >= 3 ATR)")
            if nb in broken or not c[i] > neck + 0.3 * a[i]: continue
            if d1 - d0 > fresh:
                if nb not in late: late.add(nb); add("breaks too late")
                continue
            broken.add(nb)
            add("neckline breaks in time")
            base = dict(leg=n_, s=s, neck=neck, nb=nb, lows=run, brk=i, A=a[i], L=g["L"], H=g["H"], iL=g["iL"], iH=iH, T1m=neck + height)
            if i + 1 < min(g["end"], N) and c[i + 1] > c[i]:
                add("E-break signals (next bar continued)")
                sig.append(dict(base, v="E-break", i=i + 1, stop=l[run[-1]] - 0.5 * a[i], touch=None))
            touch = None
            for j in range(i + 1, min(i + 25, g["end"], N)):
                if c[j] < neck - 1.0 * a[i]: add("retest voided"); break
                if touch is None and l[j] <= neck + 0.3 * a[i]: touch = j; add("retest touched")
                if touch is not None and c[j] - o[j] >= body * a[i] and c[j] > neck:
                    add("E-retest signals (confirm candle)")
                    sig.append(dict(base, v="E-retest", i=j, stop=l[i + 1:j + 1].min() - 0.5 * a[i], touch=touch))
                    break
    P = W[1]["P"]
    out, taken = [], set()
    for x in sorted(sig, key=lambda x: (x["i"], x["brk"])):
        key = (x["v"], x["s"], x["i"])
        if key in taken: continue
        taken.add(key); x["T"] = pd.Timestamp(P["end"][x["i"]]); out.append(x)
    if "f" in W and out:
        tr = trend(W, np.array([x["T"].to_datetime64() for x in out], dtype="datetime64[ns]"))
        for x, t in zip(out, tr): x["trend_ok"] = bool(t == x["s"])
    else:
        for x in out: x["trend_ok"] = True
    return out
