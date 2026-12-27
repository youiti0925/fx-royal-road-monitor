"""scalp_3tf experiment (not a verification). Data USDJPY < 2024-02-01 only (own.load).
Everything is computed in "buy form": for sells prices are multiplied by -1."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own
from own import PIP

EXTRA = 0.5
MID = dict(chan="k5low", strength="atr3", tl="p2", stop="low1", tp="fibch", wall="two", day=True, streak=3)
ALT = dict(chan=["k3low", "k8low", "k5high"], strength=["atr2", "atr5", "half"], tl=["env", "p3"],
           stop=["swing", "low3"], tp=["orange", "ext"], day=[False], streak=[2, 0])
NS_MIN = 60_000_000_000


def pivots_low(l, k):
    """indices p with a strict low vs k left and <= k right; known at bar p+k."""
    s = pd.Series(l)
    left = s.shift(1).rolling(k).min().values
    right = s[::-1].shift(1).rolling(k).min().values[::-1]
    return np.flatnonzero((l < left) & (l <= right))


def bars5(m):
    key = m.t.dt.floor("5min")
    g = m.groupby(key.values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    d = {k: g[k].values.astype(float) for k in "ohlc"}
    d["start"] = g.index.values.astype("datetime64[ns]")
    return d


class Data:
    def __init__(self):
        m = self.m = own.load()
        assert m.t.max() < pd.Timestamp("2024-02-01")
        self.t = m.t.values.astype("datetime64[ns]")
        self.N = len(self.t)
        bid = [m["Bid" + k].values.astype(float) for k in ("Open", "High", "Low", "Close")]
        ask_o = np.maximum(m.AskOpen.values.astype(float), bid[0] + 0.4 * PIP)
        self.spread = (ask_o - bid[0]) / PIP
        self.B = {tf: own.bars(m, tf) for tf in ("H1", "H4", "D")}
        self.B["M5"] = bars5(m)
        tn = self.t.astype("int64")
        self.x, self.n = {}, {}
        for tf, mins in (("H1", 60), ("M5", 5)):
            st = self.B[tf]["start"].astype("int64")
            cur = np.searchsorted(st, tn, side="right") - 1         # index of the forming bar = number of closed bars
            self.n[tf] = cur
            self.x[tf] = cur + (tn - st[cur]) / (mins * NS_MIN)
        ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")
        self.day = ny.dt.floor("D").values
        self.hour = m.t.dt.hour.values
        self.year = np.where(self.t < np.datetime64("2022-02-11"), 0, np.where(self.t < np.datetime64("2023-02-01"), 1, 2))
        self.side = {}
        for s in (1, -1):
            o, h, l, c = bid
            S = dict(fill=s * (ask_o if s > 0 else bid[0]))
            if s > 0:
                S.update(o=o, h=h, l=l, c=c, xo=o, xh=h, xl=l)      # o/h/l/c = bid chart; x* = exit side (bid)
            else:
                ah = np.maximum(m.AskHigh.values.astype(float), h + 0.4 * PIP)
                al = np.maximum(m.AskLow.values.astype(float), l + 0.4 * PIP)
                S.update(o=-o, h=-l, l=-h, c=-c, xo=-ask_o, xh=-al, xl=-ah)  # sells exit on ask
            for tf in ("H1", "H4", "D", "M5"):
                S[tf] = own.mirror(self.B[tf], s)
            b5 = S["M5"]
            pc = np.r_[b5["c"][0], b5["c"][:-1]]
            tr = np.maximum(b5["h"], pc) - np.minimum(b5["l"], pc)
            S["atr5"] = pd.Series(tr).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().values
            S["piv1"] = pivots_low(S["l"], 3)
            self.side[s] = S
        self.cache = {}

    # ---------- 1H channel ----------
    def channel_bars(self, s, reading):
        """per count n of closed H1 bars: valid, intercept of lower line, slope, width, p1, p2."""
        b = self.side[s]["H1"]; h, l, c = b["h"], b["l"], b["c"]; N = len(c)
        k = int(reading[1]); high = reading.endswith("high")
        piv = pivots_low(-h if high else l, k)
        y = h if high else l
        out = np.full((N + 1, 6), np.nan); out[:, 0] = 0
        j = 0; cur = None; broken = False
        for n in range(1, N + 1):
            new = False
            while j < len(piv) and piv[j] + k <= n - 1:
                j += 1; new = True
            if new and j >= 2:
                p1, p2 = piv[j-2], piv[j-1]
                sl = (y[p2] - y[p1]) / (p2 - p1)
                cur = None; broken = False
                if sl > 0:
                    q = np.arange(p1, p2 + k + 1)
                    line = y[p1] + sl * (q - p1)
                    if high:
                        w = float((line - l[q]).max()); b0 = y[p1] - sl * p1 - w
                    else:
                        w = float((h[q] - line).max()); b0 = y[p1] - sl * p1
                    if w > 0:
                        cur = (b0, sl, w, p1, p2)
                        r = np.arange(p2 + 1, n)
                        broken = bool((c[r] < b0 + sl * r - 1e-9).any())
            elif cur is not None and not broken:
                broken = c[n-1] < cur[0] + cur[1] * (n - 1) - 1e-9
            if cur is not None:
                out[n] = (0 if broken else 1, *cur)
        return out

    def channel(self, reading):
        """per minute and side: ok (this side's channel is the selected one), lower, width, slope, b0, stop_day."""
        if ("ch", reading) in self.cache: return self.cache["ch", reading]
        n, x = self.n["H1"], self.x["H1"]
        t1 = self.B["H1"]["start"]
        C = {}
        for s in (1, -1):
            A = self.channel_bars(s, reading)[n]
            valid = A[:, 0] == 1
            p2 = np.where(np.isnan(A[:, 5]), -1, A[:, 5]).astype(int)
            C[s] = dict(valid=valid, alive=~np.isnan(A[:, 1]), b0=A[:, 1], sl=A[:, 2], w=A[:, 3],
                        p1=A[:, 4], p2=p2, low=A[:, 1] + A[:, 2] * x)
        for s in (1, -1):
            a, o = C[s], C[-s]
            a["ok"] = a["valid"] & (~o["valid"] | (a["p2"] > o["p2"]) | ((a["p2"] == o["p2"]) & (s > 0)))
        ev = np.zeros(self.N, bool)
        for s in (1, -1):
            a = C[s]; h, c = self.side[s]["h"], self.side[s]["c"]
            top = a["low"] + a["w"]
            prevc = np.r_[c[0], c[:-1]]
            reach = a["ok"] & (h >= top) & (prevc < top)
            # break: the selected channel turned invalid because an H1 close went under it
            same = np.r_[False, (a["p2"][1:] == a["p2"][:-1])]
            brk_after = np.r_[False, a["ok"][:-1]] & same & a["alive"] & ~a["valid"]
            e = reach.copy()
            e[:-1] |= brk_after[1:]        # flag on the minute before, used strictly-before below
            ev |= e
        prior = pd.Series(ev.astype(int)).groupby(self.day).cumsum().values - ev
        C["stopday"] = prior > 0
        self.cache["ch", reading] = C
        return C

    # ---------- 5M counter move, trend line, 1M break ----------
    def candidates(self, s, strength, tl):
        key = ("cand", s, strength, tl)
        if key in self.cache: return self.cache[key]
        S = self.side[s]; b = S["M5"]; H, L = b["h"], b["l"]; atr = S["atr5"]
        k = 3 if tl == "p3" else 2
        piv = pivots_low(-H, k)
        o1, h1, c1 = S["o"], S["h"], S["c"]; x5 = self.x["M5"]
        first = np.searchsorted(self.n["M5"], np.arange(len(H) + 1))
        W = self.channel(MID["chan"])[s]["w"] if strength == "half" else None
        out = []; used = set()
        thr = None if strength == "half" else float(strength[3:])
        for n in range(30, len(H)):              # n = forming 5M bar; bars < n are closed
            lo = n - 24
            p = lo + int(np.argmax(H[lo:n]))
            if p in used or n - p < 3: continue
            low = L[p:n].min()
            i0 = first[n]
            need = 0.5 * W[i0] if thr is None else thr * atr[n-1]
            if not (H[p] - low >= need): continue
            if tl == "env":
                q = np.arange(p + 1, n)
                sl = (H[q] - H[p]) / (q - p)
                m = int(np.argmax(sl)); slope = sl[m]; p2 = p + 1 + m
            else:
                a, z = np.searchsorted(piv, [p + 2, n - k])
                if a >= z: continue
                q = piv[a:z]
                sl = (H[q] - H[p]) / (q - p)
                m = int(np.argmax(sl)); slope = sl[m]; p2 = int(q[m])
                r = np.arange(p + 1, n)
                if (H[r] > H[p] + slope * (r - p) + 1e-9).any(): continue
            if slope >= 0: continue
            for j in range(i0, min(first[n+1], self.N - 1)):
                line = H[p] + slope * (x5[j] - p)
                if c1[j-1] < line and h1[j] >= line:
                    used.add(p)
                    out.append(dict(s=s, j=j, i=j + 1, p=p, p2=int(p2), slope=float(slope), H0=float(H[p]), line=float(line)))
                    break
        self.cache[key] = out
        return out

    # ---------- wall ----------
    def walls(self, s):
        if ("wall", s) in self.cache: return self.cache["wall", s]
        S = self.side[s]; out = {}
        for tf, k in (("H4", 5), ("D", 3)):
            b = S[tf]; h, c = b["h"], b["c"]
            piv = pivots_low(-h, k)
            brk = np.full(len(piv), np.datetime64("2100-01-01", "ns"))
            for a, p in enumerate(piv):
                above = np.flatnonzero(c[p+1:] > h[p])
                if len(above): brk[a] = b["end"][p + 1 + above[0]]
            known = b["end"][np.minimum(piv + k, len(h) - 1)]
            out[tf] = (h[piv], b["end"][piv], known, brk)
        self.cache["wall", s] = out
        return out

    def walled(self, s, i, price, reading):
        if reading == "off": return False
        now = self.t[i]; W = self.walls(s)
        def live(tf):
            lv, at, known, brk = W[tf]
            m = (known <= now) & (brk > now) & (at >= now - np.timedelta64(120, "D"))
            return lv[m]
        if reading == "single":
            lv = live("D"); d = (lv - price) / PIP
            return bool(((d >= 0) & (d <= 30)).any())
        lv = np.sort(np.r_[live("H4"), live("D")])
        if len(lv) < 2: return False
        top = lv[1:][np.diff(lv) <= 10 * PIP]
        d = (top - price) / PIP
        return bool(((d >= 0) & (d <= 15)).any())

    # ---------- stop / target ----------
    def move(self, s, i, p):
        """lowest low from the peak 5M bar to the bar before the break bar (j = i-1), and that minute."""
        a = int(np.searchsorted(self.t, self.B["M5"]["start"][p]))
        l = self.side[s]["l"]
        b = max(a + 1, i - 1)
        m = a + int(np.argmin(l[a:b]))
        return a, m, float(l[m])

    def stop(self, c, reading):
        s, i = c["s"], c["i"]
        a, m, low = self.move(s, i, c["p"])
        if reading == "swing":
            piv = self.side[s]["piv1"]
            z = np.searchsorted(piv, i - 2 - 3, side="right")   # confirmed by bar j-1
            if z and piv[z-1] >= a: low = float(self.side[s]["l"][piv[z-1]])
        return low - (3 if reading == "low3" else 1) * PIP

    def target(self, c, reading, chan):
        """(function of minute slice -> target prices, label) or None."""
        s, i = c["s"], c["i"]; fill = self.side[s]["fill"][i]
        if reading == "fibch":
            C = chan[s]
            if not C["alive"][i]: return None
            b0, sl, w = C["b0"][i], C["sl"][i], C["w"][i]; x = self.x["H1"]
            for r in (0, .236, .382, .5, .618, .786, 1.0):
                if b0 + sl * x[i] + r * w > fill + 1e-9:
                    return (lambda a, b, r=r: b0 + sl * x[a:b] + r * w), f"{r*100:.1f}%"
            return None
        _, m, low = self.move(s, i, c["p"])
        if reading == "orange":
            x = self.x["M5"]; H0, sl, p = c["H0"], c["slope"], c["p"]
            w = H0 + sl * (x[m] - p) - low
            for r in (.382, .618, 1.0, 1.272, 1.618):
                if H0 + sl * (x[i] - p) + r * w > fill + 1e-9:
                    return (lambda a, b, r=r: H0 + sl * (x[a:b] - p) + r * w), f"{r*100:.1f}%"
            return None
        for r in (.618, .786, 1.0, 1.272, 1.618):
            v = low + r * (c["H0"] - low)
            if v > fill + 1e-9:
                return (lambda a, b, v=v: np.full(b - a, v)), f"{r*100:.1f}%"
        return None

    # ---------- walk (same minute stop+target = stop) ----------
    def walk(self, s, i, stop, tg, kc):
        S = self.side[s]; o, h, l = S["xo"], S["xh"], S["xl"]
        a, step = i, 120
        while a < kc:
            b = min(kc, a + step)
            T = tg(a, b)
            hs = l[a:b] <= stop + 1e-9
            ht = h[a:b] >= T - 1e-9
            any_ = hs | ht
            if any_.any():
                q = int(np.argmax(any_)); k = a + q
                if hs[q]: return min(o[k], stop), k, "stop"
                return (max(o[k], T[q]) if k > i else T[q]), k, "target"
            a, step = b, step * 4
        if kc < self.N: return o[kc], kc, "broke"
        return S["c"][self.N-1], self.N - 1, "end"

    def break_minute(self, s, i, chan):
        """first minute after an H1 close under the lower line of the channel held at entry (N if none)."""
        C = chan[s]; c = self.side[s]["H1"]["c"]; q = int(self.n["H1"][i]); step = 48
        while q < len(c):
            r = np.arange(q, min(len(c), q + step))
            m = c[r] < C["b0"][i] + C["sl"][i] * r - 1e-9
            if m.any(): return int(np.searchsorted(self.n["H1"], r[int(np.argmax(m))] + 1))
            q += step; step *= 4
        return self.N

    def one(self, c, cfg, chan):
        """outcome dict of one candidate, or None when it cannot be placed."""
        s, i = c["s"], c["i"]; fill = self.side[s]["fill"][i]
        stop = self.stop(c, cfg["stop"])
        if not stop < fill: return None
        tg = self.target(c, cfg["tp"], chan)
        if tg is None: return None
        f, lab = tg
        ex, k, how = self.walk(s, i, stop, f, self.break_minute(s, i, chan))
        t0 = float(f(i, i + 1)[0])
        return dict(s=s, i=i, k=k, how=how, pips=(ex - fill) / PIP - EXTRA, stop_pips=(fill - stop) / PIP,
                    tp_pips=(t0 - fill) / PIP, spread=float(self.spread[i]), fill=s * fill, stop=s * stop, tp=s * t0, level=lab)

    # ---------- scenes (no outcome) ----------
    def eligible(self, c, cfg, chan):
        s, i = c["s"], c["i"]; C = chan[s]
        if i >= self.N or self.year[i] == 0 or not C["ok"][i]: return False
        if self.t[i] - self.t[i-1] > np.timedelta64(10, "m"): return False
        o = self.side[s]["o"][i]
        if not C["low"][i] <= o <= C["low"][i] + C["w"][i]: return False
        if cfg["day"] and chan["stopday"][i]: return False
        return not self.walled(s, i, o, cfg["wall"])

    def scenes(self, cfg):
        chan = self.channel(cfg["chan"])
        cs = [c for s in (1, -1) for c in self.candidates(s, cfg["strength"], cfg["tl"]) if self.eligible(c, cfg, chan)]
        return sorted(cs, key=lambda c: (c["i"], -c["s"])), chan
