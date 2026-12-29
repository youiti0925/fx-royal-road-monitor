"""EXPERIMENT (実験; no study_gate.py). Top-down candidate generator, ../PREREG.md.
python -B td.py  -> must-pass check of 2022-05-31 only (no totals)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own

JST = pd.Timedelta("9h")
PIP = 0.01
START, CUT = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
K = dict(D=3.0, H4=2.0, H1=1.5)


def load():
    """M1 -> (m1, m5 frame with bid and floored-ask OHLC)."""
    m = own.load()
    m = m[(m.t >= START) & (m.t < CUT)].reset_index(drop=True)
    for k in ("Open", "High", "Low", "Close"):
        m["Ask" + k] = np.maximum(m["Ask" + k].values, m["Bid" + k].values + 0.4 * PIP)
    ag = {f"{s}{k}": v for s in ("Bid", "Ask") for k, v in (("Open", "first"), ("High", "max"), ("Low", "min"), ("Close", "last"))}
    m5 = m.groupby(m.t.dt.floor("5min").values).agg(ag)
    m5.insert(0, "t", m5.index)
    return m, m5.reset_index(drop=True)


def zigzag(b, k):
    """confirmed swings [(kind +1 high / -1 low, extreme bar, confirming bar)], causal."""
    h, l, a = b["h"], b["l"], b["a"]
    out, d, hi, lo, ext = [], 0, 13, 13, 13
    for i in range(14, len(h)):
        if d == 0:
            if h[i] > h[hi]: hi = i
            if l[i] < l[lo]: lo = i
            if hi < i and h[hi] - l[i] >= k * a[i]:
                out.append((1, hi, i)); d = -1; ext = hi + 1 + int(np.argmin(l[hi + 1:i + 1]))
            elif lo < i and h[i] - l[lo] >= k * a[i]:
                out.append((-1, lo, i)); d = 1; ext = lo + 1 + int(np.argmax(h[lo + 1:i + 1]))
        elif d == 1:
            if h[i] > h[ext]: ext = i
            elif h[ext] - l[i] >= k * a[i]:
                out.append((1, ext, i)); d = -1; ext = ext + 1 + int(np.argmin(l[ext + 1:i + 1]))
        else:
            if l[i] < l[ext]: ext = i
            elif h[i] - l[ext] >= k * a[i]:
                out.append((-1, ext, i)); d = 1; ext = ext + 1 + int(np.argmax(h[ext + 1:i + 1]))
    return out


def prepare(m5):
    B = {tf: own.bars(m5, tf) for tf in ("D", "H4", "H1")}
    S = {}
    for s in (1, -1):
        b = {tf: own.mirror(B[tf], s) for tf in B}
        S[s] = dict(b=b, z={tf: zigzag(b[tf], K[tf]) for tf in b})
    return B, S


def legs_of(S):
    """qualifying daily legs of both sides, with their zone bar and end (H1 bar index)."""
    legs = []
    for s in (1, -1):
        D, H1, z = S[s]["b"]["D"], S[s]["b"]["H1"], S[s]["z"]["D"]
        for (k0, i0, _), (k1, i1, c) in zip(z, z[1:]):
            if not (k0 == -1 and k1 == 1): continue
            H, L = D["h"][i1], D["l"][i0]
            if H < D["h"][max(0, c - 59):c + 1].max(): continue
            x, y = np.searchsorted(H1["start"], D["start"][i1]), np.searchsorted(H1["start"], D["end"][i1])
            legs.append(dict(s=s, L=L, H=H, iL=i0, iH=i1, conf=D["end"][c], topbar=int(x + np.argmax(H1["h"][x:y]))))
    legs.sort(key=lambda g: g["conf"])
    for n, g in enumerate(legs):
        D, H1 = S[g["s"]]["b"]["D"], S[g["s"]]["b"]["H1"]
        t0 = g["topbar"] + 1
        rng = g["H"] - g["L"]
        g["f382"], g["f618"], g["f786"] = (g["H"] - r * rng for r in (0.382, 0.618, 0.786))
        N = len(H1["c"])
        # first H1 bar index at which the leg is no longer active
        end, why = N, "data end"
        over = np.nonzero(H1["h"][t0:] > g["H"])[0]
        if len(over): end, why = t0 + int(over[0]), "top exceeded"
        bad = np.nonzero(D["c"][g["iH"] + 1:] < g["f786"])[0]
        if len(bad):
            e = int(np.searchsorted(H1["end"], D["end"][g["iH"] + 1 + int(bad[0])], side="left"))
            if e < end: end, why = e, "daily close beyond 78.6%"
        if n + 1 < len(legs):
            e = int(np.searchsorted(H1["end"], legs[n + 1]["conf"], side="left"))
            if e < end: end, why = e, "newer leg"
        g["from"] = int(np.searchsorted(H1["end"], g["conf"], side="left"))
        g["end"], g["why"], g["id"] = end, why, n
        z = np.nonzero(H1["l"][t0:] <= g["f382"])[0]
        g["zone"] = t0 + int(z[0]) if len(z) else None
    return legs


def chain(H1, lows, i, zone):
    """lows: [(bar, conf)] of the H1 zigzag. The run of not-lower lows known at bar i."""
    known = [b for b, c in lows if c <= i and b >= zone]
    if not known: return []
    run = [known[-1]]
    for b in reversed(known[:-1]):
        if H1["l"][run[0]] >= H1["l"][b] - 0.5 * H1["a"][run[0]]: run.insert(0, b)
        else: break
    return run


def generate(S, legs):
    sig, funnel, log = [], [], []
    for g in legs:
        s = g["s"]
        H1 = S[s]["b"]["H1"]; o, h, l, c, a = (H1[k] for k in "ohlca")
        N = len(c)
        row = dict(leg=g["id"], side=s, active=g["from"] < g["end"], zone=False, patterns=0, low_height=0, breaks=0, retests=0)
        funnel.append(row)
        if not row["active"] or g["zone"] is None or g["zone"] >= g["end"]: continue
        row["zone"] = True
        lows = [(b, cf) for kk, b, cf in S[s]["z"]["H1"] if kk == -1 and b >= g["zone"]]
        broken, seen, small = set(), set(), set()
        for i in range(max(g["zone"], g["from"]), g["end"]):
            run = chain(H1, lows, i, g["zone"])
            if len(run) < 2: continue
            nb = run[0] + int(np.argmax(h[run[0]:run[-1] + 1])); neck = h[nb]
            height = neck - l[run].min()
            if height < 3.0 * a[i]: small.add(nb); continue
            seen.add(nb)
            if nb in broken or not c[i] > neck + 0.3 * a[i]: continue
            broken.add(nb)
            base = dict(leg=g["id"], s=s, neck=neck, nb=nb, lows=list(run), brk=i, A=a[i], zone=g["zone"], L=g["L"], H=g["H"], iL=g["iL"], iH=g["iH"])
            log.append(base)
            sig.append(dict(base, v="E-break", i=i, stop=l[run[-1]] - 0.5 * a[i], touch=None))
            touch = None
            for j in range(i + 1, min(i + 25, g["end"], N)):
                if c[j] < neck - 1.0 * a[i]: break
                if touch is None and l[j] <= neck + 0.3 * a[i]: touch = j
                if touch is not None and c[j] > o[j] and c[j] > neck:
                    sig.append(dict(base, v="E-retest", i=j, stop=l[i + 1:j + 1].min() - 0.5 * a[i], touch=touch))
                    row["retests"] += 1
                    break
        row.update(patterns=len(seen), low_height=len(small - seen), breaks=len(broken))
    H1 = S[1]["b"]["H1"]
    out, taken = [], set()
    for x in sorted(sig, key=lambda x: (x["i"], x["brk"])):
        key = (x["v"], x["s"], x["i"])
        if key in taken: continue
        taken.add(key)
        x["T"] = pd.Timestamp(H1["end"][x["i"]])
        sw = S[x["s"]]["z"]["H4"]; H4 = S[x["s"]]["b"]["H4"]
        x["h4highs"] = sorted(float(H4["h"][b]) for kk, b, cf in sw if kk == 1 and H4["end"][cf] <= H1["end"][x["i"]])
        out.append(x)
    return out, funnel, log


def price(x, entry_mid):
    """targets given the entry price in mirrored terms."""
    T2 = x["H"]
    above = [v for v in x["h4highs"] if v > entry_mid]
    T1 = min(above[0], T2) if above else T2
    return T1, T2


class Market:
    def __init__(self, m, m5):
        self.t1 = m.t.values.astype("datetime64[ns]"); self.ask = m.AskOpen.values; self.bid = m.BidOpen.values
        self.t = m5.t.values.astype("datetime64[ns]")
        self.q = {k: m5[k].values for k in m5.columns if k != "t"}
        ny = (m5.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")).dt.normalize()
        self.day = ny.values
        self.wd = np.unique(self.day[pd.DatetimeIndex(self.day).dayofweek < 5])

    def entry(self, T, s):
        """first M1 open at/after T: (M5 index, price in mirrored terms, time)."""
        k = int(np.searchsorted(self.t1, np.datetime64(T, "ns")))
        if k >= len(self.t1): return None
        px = self.ask[k] if s > 0 else -self.bid[k]
        return int(np.searchsorted(self.t, self.t1[k], side="right")) - 1, float(px), pd.Timestamp(self.t1[k])


def resolve(S, sigs, M):
    """attach entry, targets (mirrored prices) to each signal."""
    out = []
    for x in sigs:
        e = M.entry(x["T"], x["s"])
        if e is None: continue
        i, px, when = e
        T1, T2 = price(x, px)
        ok = T2 > px and px > x["stop"]
        out.append(dict(x, m5=i, entry=px, when=when, T1=T1, T2=T2, valid=ok, rr=(T1 - px) / (px - x["stop"]) if ok else np.nan))
    return out


def run_all():
    m, m5 = load()
    B, S = prepare(m5)
    legs = legs_of(S)
    sigs, funnel, log = generate(S, legs)
    M = Market(m, m5)
    return m, m5, B, S, legs, resolve(S, sigs, M), funnel, log, M


def jst(t): return str(pd.Timestamp(t) + JST)


def mustpass():
    m, m5, B, S, legs, sigs, funnel, log, M = run_all()
    NOW = pd.Timestamp("2022-05-31 00:00")          # 09:00 JST
    hit = [x for x in sigs if x["v"] == "E-retest" and x["s"] == 1 and abs(x["T"] - NOW) <= pd.Timedelta("1h")]
    good = [x for x in hit if x["valid"] and abs(x["stop"] - 127.35) <= .10 and abs(x["T1"] - 129.78) <= .10 and abs(x["T2"] - 131.35) <= .10]
    for x in hit:
        print("signal T", jst(x["T"]), "entry", round(x["entry"], 3), "stop", round(x["stop"], 3), "T1", round(x["T1"], 3), "T2", round(x["T2"], 3), "RR", round(x["rr"], 2), "neck", round(x["neck"], 3))
    print("MUST-PASS", "OK" if good else "FAIL")
    H1, D, H4 = S[1]["b"]["H1"], S[1]["b"]["D"], S[1]["b"]["H4"]
    print("-- diagnosis --")
    for g in legs:
        if g["conf"] < np.datetime64("2022-07-01"):
            print("leg", g["id"], g["s"], "L", round(g["L"], 3), str(D["start"][g["iL"]])[:10], "H", round(g["H"], 3), str(D["start"][g["iH"]])[:10], "conf", jst(g["conf"]),
                  "zone", jst(H1["start"][g["zone"]]) if g["zone"] is not None else None, "f382/618/786", [round(g[k], 2) for k in ("f382", "f618", "f786")], "end", jst(H1["start"][min(g["end"], len(H1["c"]) - 1)]), g["why"])
    print("daily swings", [(k, str(D["start"][b])[:10], round(float((D["h"] if k > 0 else D["l"])[b]), 2), "conf " + str(D["end"][c])[:10]) for k, b, c in S[1]["z"]["D"] if D["start"][b] < np.datetime64("2022-07-01")])
    a, b = np.datetime64("2022-05-23"), np.datetime64("2022-06-01")
    print("H1 lows", [(jst(H1["start"][q])[5:16], round(float(H1["l"][q]), 3), "conf " + jst(H1["end"][c])[5:16], "atr %.2f" % H1["a"][q]) for k, q, c in S[1]["z"]["H1"] if k < 0 and a <= H1["start"][q] < b])
    print("breaks", [(jst(H1["end"][x["brk"]])[5:16], round(float(x["neck"]), 3), "neckbar " + jst(H1["start"][x["nb"]])[5:16], "A %.3f" % x["A"], [round(float(H1["l"][q]), 2) for q in x["lows"]]) for x in log if x["s"] > 0 and a <= H1["start"][x["brk"]] < b])
    print("H4 highs known", [(str(H4["start"][q])[5:13], round(float(H4["h"][q]), 3)) for k, q, c in S[1]["z"]["H4"] if k > 0 and H4["end"][c] <= np.datetime64(NOW)][-15:])


if __name__ == "__main__":
    mustpass()
