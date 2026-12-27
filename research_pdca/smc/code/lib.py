"""SMC experiment (NOT a verification; study_gate has not passed). USDJPY < 2024-02-01 only (own.load).
Everything is in "buy form": for sells prices are multiplied by -1."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own
from own import PIP

START, SPLIT, END = (np.datetime64(x, "ns") for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
PAIRS = (("D", "M15"), ("H4", "M15"), ("H1", "M5"))
# middle reading (every number is in ASSUMPTIONS.csv)
MID = dict(k=3,            # swing = k bars each side
           mom=2.0,        # momentum body >= mom x previous body
           mom_atr=1.0,    # and >= mom_atr x ATR14
           tol=0.3,        # two lows within tol x ATR = one support line
           line_life=96,   # bars
           reclaim=3,      # bars to close back above the line
           wait=96,        # lower-frame bars from zone touch to entry
           seq=24)         # P8: lower-frame bars from spike low to momentum candle / CHoCH
MIN1 = np.timedelta64(1, "m")


def frame(m, tf):
    if tf == "M5":
        key = m.t.dt.floor("5min")
        g = m.groupby(key.values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
        b = {k: g[k].values.astype(float) for k in "ohlc"}
        b["start"] = g.index.values.astype("datetime64[ns]")
        b["end"] = (g.index + pd.Timedelta("5min")).values.astype("datetime64[ns]")
    else:
        b = own.bars(m, tf)
        b.pop("a")
        if tf in ("H4", "D"):      # drop the Friday 17:00 NY stub bars (as clean_v2)
            ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
            keep = np.asarray(~((ny.dayofweek == 4) & (ny.hour >= 17)))
            b = {k: v[keep] for k, v in b.items()}
    pc = np.r_[b["c"][0], b["c"][:-1]]
    tr = np.maximum(b["h"], pc) - np.minimum(b["l"], pc)
    b["atr"] = pd.Series(tr).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().values
    return b


def pivots_low(l, k):
    s = pd.Series(l)
    left = s.shift(1).rolling(k).min().values
    right = s[::-1].shift(1).rolling(k).min().values[::-1]
    return np.flatnonzero((l < left) & (l <= right))


def structure(b, k):
    """trend after each closed bar; events (bar, dir, 'BOS'|'CHoCH', broken pivot, origin index)."""
    h, l, c = b["h"], b["l"], b["c"]
    ph, pl = pivots_low(-h, k), pivots_low(l, k)
    iH = iL = 0; lastH = lastL = None; usedH = usedL = False
    trend = np.zeros(len(c), int); s = 0; ev = []
    for i in range(len(c)):
        while iH < len(ph) and ph[iH] + k <= i: lastH, usedH = int(ph[iH]), False; iH += 1
        while iL < len(pl) and pl[iL] + k <= i: lastL, usedL = int(pl[iL]), False; iL += 1
        if lastH is not None and not usedH and c[i] > h[lastH]:
            usedH = True
            ev.append((i, 1, "CHoCH" if s == -1 else "BOS", lastH, lastH + int(np.argmin(l[lastH:i + 1]))))
            s = 1
        elif lastL is not None and not usedL and c[i] < l[lastL]:
            usedL = True
            ev.append((i, -1, "CHoCH" if s == 1 else "BOS", lastL, lastL + int(np.argmax(h[lastL:i + 1]))))
            s = -1
        trend[i] = s
    return trend, ev, ph, pl


def momentum(b, P):
    body = b["c"] - b["o"]
    prev = np.r_[np.inf, np.abs(body[:-1])]
    with np.errstate(invalid="ignore"):
        return (body > 0) & (body >= P["mom"] * prev) & (body >= P["mom_atr"] * b["atr"])


def zone_from(b, m):
    """demand zone = the one candle before momentum candle m (wick to wick); FVG = (high[m-1], low[m+1])."""
    fvg = None
    if m + 1 < len(b["c"]) and b["l"][m + 1] > b["h"][m - 1]:
        fvg = (b["h"][m - 1], b["l"][m + 1])
    return b["l"][m - 1], b["h"][m - 1], fvg


def zones(b, st, P):
    """buy-side zones on one frame. kind strong / weak. 'known' = bar index at whose close the zone exists."""
    trend, ev, ph, pl = st; k = P["k"]
    h, l, c = b["h"], b["l"], b["c"]; n = len(c)
    mom = momentum(b, P); out, used = [], set()

    def add(kind, q, last, known0, pH, label):
        ms = np.flatnonzero(mom[max(q, 1):last + 1]) + max(q, 1)
        if not len(ms): return
        m = int(ms[0])
        if (kind, m) in used or m + 1 >= n: return
        used.add((kind, m))
        lo, hi, fvg = zone_from(b, m)
        out.append(dict(kind=kind, q=int(q), m=m, known=int(max(known0, m + 1)), lo=lo, hi=hi, fvg=fvg,
                        prev=h[pH], pH=int(pH), label=label, brk=int(known0)))

    for i, d, label, pH, q in ev:
        if d == 1: add("strong", q, i, i, pH, label)
    for q in pl:
        j = np.searchsorted(ph, q) - 1
        if j < 0 or j + 1 >= len(ph): continue
        pH, pH2 = ph[j], ph[j + 1] if ph[j + 1] > q else None
        if pH2 is None or pH2 + k >= n: continue
        if h[pH2] >= h[pH] or (c[q:pH2 + k + 1] > h[pH]).any() or l[q + 1:pH2 + 1].min() < l[q]: continue
        add("weak", q, pH2, pH2 + k, pH, "weak")
    return out


def lines_and_grabs(b, st, P):
    """support lines (two pivot lows within tol x ATR) and what happens first below them."""
    k = P["k"]; pl = st[3]; l, c, atr = b["l"], b["c"], b["atr"]; n = len(c)
    out = []
    for a, p2 in enumerate(pl):
        born = p2 + k
        if born >= n or not atr[born] > 0: continue
        line = None
        for p1 in pl[:a][::-1]:
            if p2 - p1 > P["line_life"]: break
            if p2 - p1 <= k or abs(l[p1] - l[p2]) > P["tol"] * atr[born]: continue
            lev = min(l[p1], l[p2])
            if (c[p1:born + 1] < lev).any() or l[p1:born + 1].min() < lev: continue
            line = dict(p1=int(p1), p2=int(p2), born=int(born), lev=lev); break
        if line is None: continue
        end = min(n, born + 1 + P["line_life"])
        br = np.flatnonzero(l[born + 1:end] < line["lev"])
        line["brk"] = line["grab"] = line["spike"] = None
        if len(br):
            i = born + 1 + int(br[0]); line["brk"] = i
            back = np.flatnonzero(c[i:i + P["reclaim"]] > line["lev"])
            if len(back):
                g = i + int(back[0]); line["grab"] = g
                line["spike"] = i + int(np.argmin(l[i:g + 1]))
        # plain touch before any break: comes within tol x ATR, after having been away
        stop = line["brk"] if line["brk"] is not None else end
        line["touch"] = None; away = False
        for i in range(born + 1, stop):
            near = l[i] <= line["lev"] + P["tol"] * atr[i]
            if near and away and c[i] > line["lev"]: line["touch"] = i; break
            if not near: away = True
        out.append(line)
    return out


class Data:
    def __init__(self, P=MID):
        m = self.m = own.load()
        assert m.t.max() < pd.Timestamp("2024-02-01")
        self.P = P
        self.t = m.t.values.astype("datetime64[ns]"); self.N = len(self.t)
        bid = [m["Bid" + k].values.astype(float) for k in ("Open", "High", "Low", "Close")]
        ask = [np.maximum(m["Ask" + k].values.astype(float), b + 0.4 * PIP) for k, b in zip(("Open", "High", "Low", "Close"), bid)]
        self.spread = ask[3] - bid[3]
        self.X = {1: dict(fill=ask[0], o=bid[0], h=bid[1], l=bid[2], c=bid[3]),
                  -1: dict(fill=-bid[0], o=-ask[0], h=-ask[2], l=-ask[1], c=-ask[3])}
        self.raw = {tf: frame(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}
        self._c = {}

    def bars(self, s, tf):
        return self._get(("b", s, tf), lambda: own.mirror(self.raw[tf], s))

    def st(self, s, tf):
        return self._get(("s", s, tf), lambda: structure(self.bars(s, tf), self.P["k"]))

    def zones(self, s, tf):
        return self._get(("z", s, tf), lambda: zones(self.bars(s, tf), self.st(s, tf), self.P))

    def lines(self, s, tf):
        return self._get(("l", s, tf), lambda: lines_and_grabs(self.bars(s, tf), self.st(s, tf), self.P))

    def _get(self, k, f):
        if k not in self._c: self._c[k] = f()
        return self._c[k]

    def minute(self, when):
        """first 1m bar at/after the confirming close = next bar open."""
        return int(np.searchsorted(self.t, when))

    # ---------- entries ----------
    def nclosed(self, htf, ltf):
        return np.searchsorted(self.raw[htf]["end"], self.raw[ltf]["end"], side="right") - 1

    def entries_p9(self, s, htf, ltf, kind, what, choch, overlap="same"):
        """page 9 order: higher-frame zone -> price returns -> lower-frame confirmation.
        what: 'zone' | 'fvg' | 'grab' (zone+FVG after a liquidity grab)."""
        P = self.P; L, H = self.bars(s, ltf), self.bars(s, htf)
        J = self.nclosed(htf, ltf); trend = self.st(s, htf)[0]
        bias = (J >= 0) & (trend[np.clip(J, 0, None)] == 1)
        o, h, l, c = L["o"], L["h"], L["l"], L["c"]; n = len(c)
        ev = {i for i, d, lab, *_ in self.st(s, ltf)[1] if d == 1 and lab == "CHoCH"}
        grabs = self._get(("g", s, ltf), lambda: self._grabmap(s, ltf))
        other = self._get(("f", s, htf), lambda: self._all_fvg(s, htf))
        out = []
        for z in self.zones(s, htf):
            if z["kind"] != kind: continue
            lo, hi = z["lo"], z["hi"]; top = hi
            if what != "zone":
                if overlap == "same":
                    if z["fvg"] is None: continue
                else:               # another momentum candle's gap overlapping this box
                    cand = [(max(lo, a), min(hi, bb)) for mm, a, bb in other if mm != z["m"] and z["m"] - 50 <= mm <= z["m"] + 50
                            and min(hi, bb) > max(lo, a) and mm + 1 <= z["known"]]
                    if not cand: continue
                    top = max(x[1] for x in cand)
            start = int(np.searchsorted(L["end"], H["end"][z["known"]], side="right"))
            if start >= n: continue
            above = np.flatnonzero(l[start:] > top)
            if not len(above): continue
            a0 = start + int(above[0])
            back = np.flatnonzero(l[a0:] <= top)
            if not len(back): continue
            u = a0 + int(back[0])
            # dead if a higher-frame bar closed below the box before the return
            if (H["c"][z["known"] + 1:J[u] + 1] < lo).any(): continue
            grab = None
            for i in range(u, min(n, u + P["wait"])):
                if J[i] > z["known"] and H["c"][J[i]] < lo: break
                if what == "grab" and grab is None and i in grabs and grabs[i]["spike"] >= u: grab = grabs[i]
                if what == "grab" and grab is None: continue
                if choch: ok = i in ev
                else: ok = c[i] > o[i] and i > 0 and c[i] > c[i - 1]
                if ok and c[i] > lo and bias[i]:
                    out.append(dict(s=s, htf=htf, ltf=ltf, u=i, touch=u, z=z, lo=lo, hi=hi, grab=grab, ta=z["prev"],
                                    time=L["end"][i]))
                    break
        return out

    def entries_p8(self, s, htf, ltf, choch=True):
        """page 8 order, all on the lower frame: stop hunt -> momentum candle (box + FVG) -> CHoCH -> return -> enter.
        Higher-frame bias only."""
        P = self.P; L = self.bars(s, ltf)
        J = self.nclosed(htf, ltf); trend = self.st(s, htf)[0]
        bias = (J >= 0) & (trend[np.clip(J, 0, None)] == 1)
        o, h, l, c = L["o"], L["h"], L["l"], L["c"]; n = len(c)
        mom = self._get(("m", s, ltf), lambda: momentum(L, P))
        ev = self._get(("e", s, ltf), lambda: [(i, pH) for i, d, lab, pH, q in self.st(s, ltf)[1] if d == 1 and lab == "CHoCH"])
        evi = np.array([e[0] for e in ev])
        grabs = self._get(("g", s, ltf), lambda: self._grabmap(s, ltf))
        out, used = [], set()
        for g, line in sorted(grabs.items()):
            sp = line["spike"]
            if not bias[g]: continue
            ms = [m for m in range(sp + 1, min(n - 1, sp + P["seq"])) if mom[m] and l[m + 1] > h[m - 1] and m - 1 >= sp]
            if not ms: continue
            m = ms[0]
            if m in used: continue
            lo, hi, fvg = zone_from(L, m)
            ready = m + 1; pH = None
            if choch:
                a = np.searchsorted(evi, g)
                if a >= len(ev) or ev[a][0] > sp + P["seq"]: continue
                ready = max(ready, ev[a][0]); pH = ev[a][1]
            if l[sp + 1:ready + 1].min() < l[sp]: continue
            used.add(m)
            after = np.flatnonzero(l[ready + 1:ready + 1 + P["wait"]] <= hi)
            if not len(after): continue
            u = ready + 1 + int(after[0])
            if (c[m + 1:u] < lo).any(): continue
            # T-a: the swing high the origin wave broke (the CHoCH level; without CHoCH: last swing high before the spike)
            if pH is None:
                ph = self.st(s, ltf)[2]; j = np.searchsorted(ph, sp) - 1
                if j < 0: continue
                pH = int(ph[j])
            for i in range(u, min(n, u + P["wait"])):
                if c[i] < lo: break
                if c[i] > o[i] and c[i] > c[i - 1] and bias[i]:
                    out.append(dict(s=s, htf=htf, ltf=ltf, u=i, touch=u, m=m, lo=lo, hi=hi, fvg=fvg, grab=line, ta=h[pH],
                                    pH=int(pH), ready=ready, time=L["end"][i], choch=choch))
                    break
        return out

    def _grabmap(self, s, ltf):
        out = {}
        for x in self.lines(s, ltf):
            if x["grab"] is not None: out.setdefault(x["grab"], x)
        return out

    def _all_fvg(self, s, tf):
        b = self.bars(s, tf); mom = momentum(b, self.P); out = []
        for m in np.flatnonzero(mom):
            if 1 <= m < len(b["c"]) - 1:
                f = zone_from(b, m)[2]
                if f: out.append((int(m), f[0], f[1]))
        return out

    # ---------- places ----------
    def tb(self, s, htf, when, price):
        """nearest opposing supply box / weak high above price, known at 'when'."""
        H = self.bars(s, htf); j = int(np.searchsorted(H["end"], when, side="right")) - 1
        opp = self._get(("opp", s, htf), lambda: self._opp(s, htf))
        best = None
        for known, born, level, kind, dead, box in opp:
            if known <= j < dead and level > price and (best is None or level < best[0]):
                best = (level, kind, born, box)
        return best

    def _opp(self, s, htf):
        H = self.bars(s, htf); n = len(H["c"]); out = []
        for z in self.zones(-s, htf):
            bottom, top = -z["hi"], -z["lo"]
            over = np.flatnonzero(H["c"][z["known"] + 1:] > top)
            dead = z["known"] + 1 + int(over[0]) if len(over) else n
            out.append((z["known"], z["m"] - 1, bottom, "supply", dead, (bottom, top)))
            if z["kind"] == "weak":
                q = z["q"]; level = -self.bars(-s, htf)["l"][q]       # the weak high
                over = np.flatnonzero(H["h"][q + 1:] > level)
                dead = q + 1 + int(over[0]) if len(over) else n
                out.append((z["known"], q, level, "weak", dead, None))
        return out

    def stop_of(self, x):
        i = self.minute(x["time"])
        k = max(0, i - 1)
        return x["lo"] - (self.spread[k] + PIP)

    def walk(self, s, i, stop, target):
        """(pips, exit minute, how). Stop wins a shared minute. 0.5 pip extra cost."""
        X = self.X[s]; o, h, l = X["o"], X["h"], X["l"]; px = X["fill"][i]
        a, step = i, 512
        while a < self.N:
            b = min(self.N, a + step)
            m = (l[a:b] <= stop + 1e-9) | (h[a:b] >= target - 1e-9)
            j = int(m.argmax())
            if m[j]:
                j += a
                if l[j] <= stop + 1e-9: return (min(o[j], stop) - px) / PIP - 0.5, j, "stop"
                return (target - px) / PIP - 0.5, j, "target"
            a, step = b, step * 4
        return (X["c"][self.N - 1] - px) / PIP - 0.5, self.N - 1, "end"


def both(fn, *a, **kw):
    out = fn(1, *a, **kw) + fn(-1, *a, **kw)
    out = [x for x in out if START <= x["time"] < END]
    out.sort(key=lambda x: (x["time"], x["s"], -x["lo"]))
    seen, keep = set(), []
    for x in out:
        if (x["time"], x["s"]) not in seen:
            seen.add((x["time"], x["s"])); keep.append(x)
    return keep


def rows(D):
    """every (name dict, entries) cell of PREREG, before targets."""
    for htf, ltf in PAIRS:
        pair = f"{htf}>{ltf}"
        for kind in ("strong", "weak"):
            for what in ("zone", "fvg", "grab"):
                for choch in (False, True):
                    yield dict(order="p9", pair=pair, kind=kind, what=what, choch=choch), \
                        both(D.entries_p9, htf, ltf, kind, what, choch)
        for choch in (False, True):
            yield dict(order="p8", pair=pair, kind="-", what="sniper", choch=choch), both(D.entries_p8, htf, ltf, choch)
        for choch in (False, True):
            yield dict(order="p9-other-gap", pair=pair, kind="strong", what="fvg", choch=choch), \
                both(D.entries_p9, htf, ltf, "strong", "fvg", choch, overlap="other")
