"""Trend-first entry types P (pullback), B (break-retest), R (reversal after a Dow break): fix round 2.
All decisions use bars closed at or before the H1 signal bar's close.  Mirrored coordinates: m(x, d) = d*x.
Swings are never built across a data gap longer than a weekend (each segment is computed on its own)."""
from collections import namedtuple

from lib import *  # noqa: F403

GAP = pd.Timedelta(hours=80)
Piv = namedtuple("Piv", "i price kind conf seg")
FR = 5              # H1 swing: bars on each side
MIN_AMP = 1.0       # H1 swing: minimum amplitude in ATR(H1)
BREAK = 0.3         # B: close beyond the H1 swing, ATR(H1)
TOUCH = 0.1         # retest: distance to the level counted as a touch, ATR(H1)
BUF = 0.3           # stop buffer, ATR(H1)
FLOOR_PIPS = 15.0   # stop floor (also at least 1 ATR(H1))
MIN_ROOM = 1.5      # room to the opposing H4/D1 swing, in R
PB_FRAC = 0.38      # pullback: fraction of the H4 leg ...
PB_ATR = 1.0        # ... or this many ATR(H4)
EXT_ATR = 2.0       # no entry further than this from SMA20(H4) in trade direction, ATR(H4)
R_BREAK = 0.5       # R: H4 close beyond the higher low, ATR(H4), then held for 2 more closes


class Seg:
    """A timeframe computed segment by segment; indices are global."""

    def __init__(self, tf, bounds, level, pair, strict3=False):
        self.tf = tf
        n = len(tf.c)
        self.seg = np.searchsorted(bounds, tf.t_open.values.astype("datetime64[ns]"), "right")
        self.atr, self.state = np.full(n, np.nan), np.zeros(n, int)
        self.sma = np.full(n, np.nan)
        self.start = np.zeros(n, int)
        self.piv = []
        for s in np.unique(self.seg):
            ix = np.flatnonzero(self.seg == s)
            a, b = ix[0], ix[-1] + 1
            sub = TF(tf.df.iloc[a:b], tf.t_open[a:b], tf.t_close[a:b], pair.pip, tf.bars.tf if hasattr(tf.bars, "tf") else "X")
            self.atr[a:b] = sub.atr
            self.start[a:b] = a
            self.sma[a:b] = pd.Series(sub.c).rolling(20).mean().values
            conf, seq = sub.ws.conf_by_level[level], sub.ws.by_level[level]
            local = [Piv(a + x.i, x.price, x.kind, a + int(c), int(s)) for x, c in zip(seq, conf)]
            self.piv += local
            self.state[a:b] = states(sub.c, [Piv(x.i - a, x.price, x.kind, x.conf - a, s) for x in local], 3 if strict3 else 2)
        self.conf = np.array([x.conf for x in self.piv])

    def confirmed(self, i):
        """All pivots confirmed at or before bar i (all segments)."""
        return self.piv[:int(np.searchsorted(self.conf, i, "right"))]

    def current(self, i, n=12):
        """Last n pivots of bar i's segment confirmed at or before i, in pivot order."""
        k = int(np.searchsorted(self.conf, i, "right"))
        s = self.seg[i]
        return sorted([x for x in self.piv[max(0, k - n):k] if x.seg == s], key=lambda x: (x.i, x.kind))


def states(c, seq, need):
    """+1 when the last `need` highs AND lows each rise one after another, -1 mirror, else 0.
    An up state is 0 once any close is below the last confirmed swing low (mirror)."""
    out = np.zeros(len(c), int)
    k, hs, ls, st, broken = 0, [], [], 0, False
    for i in range(len(c)):
        new = False
        while k < len(seq) and seq[k].conf <= i:
            (hs if seq[k].kind == "H" else ls).append(seq[k])
            k += 1
            new = True
        if new:
            st = 0
            if len(hs) >= need and len(ls) >= need:
                for d in (1, -1):
                    if all(d * (b.price - a.price) > 0 for x in (hs, ls)
                           for a, b in zip(sorted(x[-need:], key=lambda p: p.i), sorted(x[-need:], key=lambda p: p.i)[1:])):
                        st = d
            broken = False
            if st:
                ref = (ls if st > 0 else hs)[-1]
                seg = c[ref.i + 1:i + 1]
                broken = bool(len(seg)) and bool((st * (seg - ref.price) < 0).any())
        elif st and not broken:
            ref = (ls if st > 0 else hs)[-1]
            broken = st * (c[i] - ref.price) < 0
        out[i] = 0 if broken else st
    return out


def h1_swings(h1, seg):
    """Fractal swings: extreme of FR bars each side and at least MIN_AMP ATR on both sides. Confirmed FR bars later."""
    out = []
    for i in range(FR, len(h1.c) - FR):
        a = seg.atr[i]
        if np.isnan(a) or seg.seg[i - FR] != seg.seg[i + FR]:
            continue
        j = max(int(seg.start[i]), i - 2 * FR - 2)
        hi, lo = h1.h[i], h1.l[i]
        if hi >= h1.h[i - FR:i + FR + 1].max() and hi > h1.h[i - FR:i].max() and \
                hi - max(h1.l[j:i + 1].min(), h1.l[i:i + FR + 1].min()) >= MIN_AMP * a:
            out.append(Piv(i, hi, "H", i + FR, int(seg.seg[i])))
        if lo <= h1.l[i - FR:i + FR + 1].min() and lo < h1.l[i - FR:i].min() and \
                min(h1.h[j:i + 1].max(), h1.h[i:i + FR + 1].max()) - lo >= MIN_AMP * a:
            out.append(Piv(i, lo, "L", i + FR, int(seg.seg[i])))
    return out


class Mir:
    def __init__(self, tf, d):
        self.c = d * tf.c
        self.h = tf.h if d > 0 else -tf.l
        self.l = tf.l if d > 0 else -tf.h
        self.hk, self.lk = ("H", "L") if d > 0 else ("L", "H")


class Ctx:
    def __init__(self, p):
        self.p = p
        h1 = p.h1
        to = h1.t_open
        self.bounds = np.array([to[i + 1] for i in np.flatnonzero(to[1:] - h1.t_close[:-1] > GAP)],
                               dtype="datetime64[ns]")
        # D1 bars are stamped by trading day; compare with a day's slack so the first day after a gap is new
        self.q1 = Seg(h1, self.bounds, LV_H1SWING, p)
        self.q4 = Seg(p.h4, self.bounds - np.timedelta64(4, "h"), LV_H4, p, strict3=True)
        self.qd = Seg(p.d1, self.bounds - np.timedelta64(30, "h"), LV_D1, p)
        self.i4 = np.searchsorted(p.h4.tc, h1.tc, "right") - 1
        self.id = np.searchsorted(p.d1.tc, h1.tc, "right") - 1
        n = len(h1.c)
        mid = np.full(len(p.h4.c), np.nan)
        for i in range(len(p.h4.c)):
            a = max(int(self.q4.start[i]), i - 149)
            mid[i] = (p.h4.h[a:i + 1].max() + p.h4.l[a:i + 1].min()) / 2
        self.mid = mid
        ok = (self.i4 >= 0) & (self.id >= 0)
        self.g4 = np.where(ok, self.q4.state[self.i4], 0)
        self.gd = np.where(ok, self.qd.state[self.id], 0)
        same = ok & (self.q4.seg[self.i4] == self.q1.seg)
        side = np.sign(h1.c - mid[self.i4])
        self.gate = np.where(same & (self.g4 == self.gd) & (side == self.g4), self.g4, 0).astype(int)
        self.gd = np.where(same, self.gd, 0)
        self.sw = h1_swings(h1, self.q1)
        self.sw_conf = np.array([x.conf for x in self.sw])
        self.m1h = {d: Mir(h1, d) for d in (1, -1)}
        self.m4 = {d: Mir(p.h4, d) for d in (1, -1)}
        cl = h1.t_close
        self.friday = np.asarray((cl.weekday == 4) & (cl.hour >= 12))
        self.n = n
        self.rejects = {}

    def last_swing(self, t, kind, after=-1):
        k = int(np.searchsorted(self.sw_conf, t, "right")) - 1
        while k >= 0 and self.sw[k].i > after and self.sw[k].seg == self.q1.seg[t]:
            if self.sw[k].kind == kind:
                return self.sw[k]
            k -= 1
        return None

    def walls(self, t, d):
        """Confirmed H4/D1 swing highs (d=+1) or lows (d=-1) beyond the signal close: (price, 'H4'|'D1')."""
        i4, idd = int(self.i4[t]), int(self.id[t])
        kind, c = self.m1h[d].hk, self.p.h1.c[t]
        out = [(x.price, "H4") for x in self.q4.confirmed(i4) if x.kind == kind and x.i >= i4 - 600 and d * (x.price - c) > 0]
        out += [(x.price, "D1") for x in self.qd.confirmed(idd) if x.kind == kind and x.i >= idd - 250 and d * (x.price - c) > 0]
        return out

    def leg(self, t, d):
        """Current H4 leg: from the last confirmed H4 swing low (mirrored) to the extreme since then."""
        i4 = int(self.i4[t])
        piv = self.q4.current(i4)
        lows = [x for x in piv if x.kind == self.m4[d].lk]
        highs = [x for x in piv if x.kind == self.m4[d].hk]
        if not lows or len(highs) < 2:
            return None
        hl, sh, prev = lows[-1], highs[-1], highs[-2]
        broke = bool((self.m4[d].c[sh.i + 1:i4 + 1] > d * sh.price).any())
        k0 = int(self.p.h1.t_open.searchsorted(self.p.h4.t_open[hl.i]))
        return hl, sh, (sh if broke else prev), k0

    def extended(self, t, d):
        i4 = int(self.i4[t])
        return d * (self.p.h1.c[t] - self.q4.sma[i4]) > EXT_ATR * self.q4.atr[i4]

    def deep_enough(self, t, d, hl, top, low):
        height = self.m1h[d].h[top] - d * hl.price
        depth = self.m1h[d].h[top] - low
        return depth >= PB_FRAC * height or depth >= PB_ATR * self.q4.atr[int(self.i4[t])]

    def finish(self, typ, t, d, stop_m, info, top_price=None):
        """Apply the stop floor, the weekend and extension filters and the room-to-wall rule. None = rejected
        (and recorded in self.rejects, for the "skipped" charts)."""
        h1, a = self.p.h1, self.q1.atr[t]
        c = d * h1.c[t]
        stop_m = min(stop_m, c - max(a, FLOOR_PIPS * self.p.pip))
        risk = c - stop_m
        walls = [(d * v, tag) for v, tag in self.walls(t, d)]
        if top_price is not None and top_price > c:
            walls.append((top_price, "直近の端"))
        if walls:
            wall, tag = min(walls)
            target = wall - TOUCH * a
        else:
            wall, tag, target = None, None, c + 2 * risk
        room = (target - c) / risk
        info = info | {"wall": None if wall is None else d * wall, "wall_tag": tag, "room": room}
        sg = {"type": typ, "bar": t, "signal_close": h1.t_close[t], "side": d, "stop": d * stop_m,
              "tph": d * target, "info": info}
        why = "金曜12時以降" if self.friday[t] else "SMA20(H4)から2ATR超の伸びすぎ" if self.extended(t, d) else \
            f"利確余地が{max(room, 0):.1f}R(1.5R未満)" if room < MIN_ROOM else None
        if why:
            key = (typ, d, info.get("top_i", info.get("rt_i")))
            self.rejects.setdefault(key, sg | {"why": why})
            return None
        return sg


def pullback(cx):
    h1 = cx.p.h1
    out, used = [], set()
    for t in range(12, cx.n):
        d = int(cx.gate[t])
        a = cx.q1.atr[t]
        if not d or np.isnan(a):
            continue
        m, i4 = cx.m1h[d], int(cx.i4[t])
        if not m.c[t] > m.h[t - 1]:
            continue
        lv = cx.leg(t, d)
        if lv is None:
            continue
        hl, sh, ph, k0 = lv
        if t - k0 < 2 * FR:
            continue
        top = k0 + int(np.argmax(m.h[k0:t + 1]))
        if top >= t - FR or (d, top) in used or m.c[t] >= m.h[top]:
            continue
        jl = top + 1 + int(np.argmin(m.l[top + 1:t + 1]))
        low, hlm, phm, sma = m.l[jl], d * hl.price, d * ph.price, d * cx.q4.sma[i4]
        if not (low > hlm and (low <= phm or low <= sma) and cx.deep_enough(t, d, hl, top, low)):
            continue
        sw = cx.last_swing(t, m.lk, after=jl)  # a real H1 higher low after the pullback bottom
        if sw is None or not d * sw.price > low:
            continue
        info = {"HL": hl.price, "SH": sh.price, "PH": ph.price, "SMA4": cx.q4.sma[i4], "pb_i": jl, "hl_i": sw.i,
                "top_i": top, "zone": "role" if low <= phm else "sma"}
        s = cx.finish("P", t, d, low - BUF * a, info, m.h[top])
        if s:
            used.add((d, top))
            out.append(s)
    return out


def break_retest(cx):
    h1 = cx.p.h1
    out = []
    for d in (1, -1):
        m = cx.m1h[d]
        highs = [x for x in cx.sw if x.kind == m.hk]
        for q, x in enumerate(highs):
            X = d * x.price
            stop_at = min(cx.n, x.i + 240)
            after = np.flatnonzero(m.c[x.i + 1:stop_at] > X + BREAK * cx.q1.atr[x.i + 1:stop_at])
            if not len(after):
                continue
            b = x.i + 1 + int(after[0])
            # X must be the latest confirmed swing high at the break bar, in the same segment
            if x.conf > b or (q + 1 < len(highs) and highs[q + 1].conf <= b) or cx.q1.seg[b] != x.seg:
                continue
            for j in range(b + 1, min(cx.n, b + 13)):
                a = cx.q1.atr[j]
                if m.c[j] < X - BREAK * a or cx.q1.seg[j] != x.seg:
                    break
                if m.l[j] > X + TOUCH * a:
                    continue
                if j < b + 2 or not m.c[j] > X:
                    continue
                if cx.gate[j] == d and (lv := cx.leg(j, d)) is not None:
                    hl, sh, ph, k0 = lv
                    if x.i > k0:
                        top = k0 + int(np.argmax(m.h[k0:x.i + 1]))
                        low = m.l[top + 1:b + 1].min() if b > top else m.l[b]
                        if cx.deep_enough(j, d, hl, top, low):
                            sw = cx.last_swing(j, m.lk, after=k0 - 1)
                            base = min(X, m.l[b + 1:j + 1].min(), d * sw.price if sw else low)
                            info = {"HL": hl.price, "SH": sh.price, "PH": ph.price, "X": x.price, "x_i": x.i,
                                    "break_i": b, "rt_i": j, "sw_i": None if sw is None else sw.i, "top_i": top}
                            whole = m.h[k0:j + 1].max()
                            s = cx.finish("B", j, d, base - BUF * a, info, whole)
                            if s:
                                out.append(s)
                break  # only the first retest
    return sorted(out, key=lambda s: s["bar"])


def reversal(cx, need_d1=True):
    """d is the NEW trade direction; u = -d is the trend being reversed."""
    p, h1, h4 = cx.p, cx.p.h1, cx.p.h4
    q4 = cx.q4
    out, windows = [], []
    for d in (-1, 1):
        u = -d
        m4, m = cx.m4[u], cx.m1h[u]
        done = set()
        for i4 in range(20, len(h4.c) - 2):
            piv = q4.current(i4 - 1)  # structure known before this close
            lows = [x for x in piv if x.kind == m4.lk]
            highs = [x for x in piv if x.kind == m4.hk]
            if len(lows) < 2 or len(highs) < 2 or q4.seg[i4 + 2] != q4.seg[i4]:
                continue
            hl = lows[-1]
            L = u * hl.price
            if (hl.i, hl.seg) in done or not m4.c[i4] < L - R_BREAK * q4.atr[i4]:
                continue
            done.add((hl.i, hl.seg))
            if not (m4.c[i4 + 1] < L and m4.c[i4 + 2] < L):  # must hold for two more closes
                continue
            # prior trend: at least 3 legs, higher highs and higher lows
            if not (u * (highs[-1].price - highs[-2].price) > 0 and u * (hl.price - lows[-2].price) > 0):
                continue
            ext = m4.h[lows[-2].i:i4 + 1].max()
            # ... that ended at a D1 swing extreme (the extreme of the last 60 daily bars)
            idd = p.d1.asof(h4.t_close[i4])
            a0 = max(0, idd - 59)
            dext = (p.d1.h[a0:idd + 1].max() if u > 0 else -p.d1.l[a0:idd + 1].min())
            if idd < 20 or np.isnan(cx.qd.atr[idd]) or ext < dext - 0.5 * cx.qd.atr[idd]:
                continue
            t0 = int(h1.t_open.searchsorted(h4.t_close[i4 + 2]))
            end = min(cx.n, t0 + 120)
            sig, stop_w = None, end
            for t in range(t0, end):
                if cx.q1.seg[t] != q4.seg[i4] or (cx.i4[t] > i4 + 2 and m4.c[cx.i4[t]] > L):
                    stop_w = t  # break failed
                    break
                a = cx.q1.atr[t]
                if m.h[t] >= L - TOUCH * a and m.c[t] < L and m.c[t] < u * h1.o[t]:  # first failed retest
                    sig, stop_w = t, end
                    break
            windows.append((d, t0, stop_w))
            if sig is None or (need_d1 and cx.gd[sig] == u):
                continue
            t, a = sig, cx.q1.atr[sig]
            sw = cx.last_swing(t, m.hk, after=t0 - 1)
            base = max(L, m.h[max(t0, t - FR):t + 1].max(), u * sw.price if sw else L)
            stop_u = base + BUF * a
            info = {"HL": hl.price, "SH": highs[-1].price, "ext": u * ext, "break_t": h4.t_close[i4], "rt_i": t,
                    "sw_i": None if sw is None else sw.i}
            s = cx.finish("R", t, d, -stop_u, info)
            if s:
                out.append(s)
    return sorted(out, key=lambda s: s["bar"]), windows
