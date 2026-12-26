"""上の足でダウの向き、下の足の押しで反転の型(二番底・逆三尊。売りは鏡)を数える。教材スライド 5,6,7,8,17,19。
どの値も判断の足の終わりまでのデータだけで決まる。勝ち負けや、後で利確・損切りに届いたかは計算しない。
値段は「買いの向き」で計算する(売りは上下を逆にする)。行には元の向きで書く。
data/ohlc/fxcm_m1 の 2022-01-01 から 2025-07-01 の前だけを読む。holdout と old は開かない。"""
import os
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd

ZOOM = Path(__file__).resolve().parents[1]
REPO = ZOOM.parents[2]
DATA = REPO / "data/ohlc/fxcm_m1"
FIRST, LIMIT = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")
COUNT_FROM = pd.Timestamp("2022-01-07")          # 最初の1週間は山谷を作る助走(AI)

MAIN = (("H4", "M15"), ("H1", "M15"))                                  # スライド17、スライド5
SMALL = (("H1", "M5"), ("M15", "M1"), ("M15", "M5"), ("M5", "M1"))     # M171 足を下げる。組の選びは AI

# 決まりの数。根拠は ../tables/assumptions.csv と ../README.md
P = dict(
    kd=5,          # 上の足の山谷 左右の本数(所有者 M166)
    kp=3,          # 型の山谷 左右の本数(AI)
    tol=0.5,       # 二番底の2つの底の差 ATR倍(CORE K34)
    head=0.5,      # 逆三尊の頭が両肩より低い幅 ATR倍(AI)
    margin=0.3,    # 抜けとみなす終値の幅 ATR倍(CORE K28)
    nextbar=1,     # 抜けの次の足が続いて入る(CORE K28)
    gap=1,         # 左の底は、押しが始まる高値の上の足より何本後か(AI)
    atlow=1,       # 型に押しの一番安い所が入る(AI)
    ext=1.0,       # 首の線を型の幅の何倍まで伸ばすか(AI)
    rswing=1,      # 後の底(右肩)も左右 kp 本の谷であること(AI。型の点は全部同じ山谷の決め方)
    top="swing",   # 押しの始まり: swing=上の足で最後に決まった山から後の一番高い所 / trend=上向きになってからの一番高い所(AI)
    buf=0.5,       # 損切りの少し外 ATR倍(所有者 M164)
    away=0.3,      # 戻りの前に首から離れる ATR倍(CORE K43 の下限を使った。読みは AI)
    touch=0.3,     # 首に戻ったとみなす ATR倍(AI)
    near=100,      # 近い反対側の山を探す上の足の本数(AI)
    wave=250,      # 大きい波の始まりを探す上の足の本数(AI。今の作りの値。記録だけ)
)


def read_m1(pair="USDJPY", cut=None):
    end = LIMIT if cut is None else min(LIMIT, pd.Timestamp(cut))
    parts = []
    for y in range(FIRST.year, end.year + 1):
        d = pd.read_csv(DATA / f"{pair}_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= FIRST) & (d.t < end)])
    m = pd.concat(parts).sort_values("t").reset_index(drop=True)
    return m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["t", "o", "h", "l", "c"]]


def _atr(h, l, c, n=14):
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = pd.Series(tr).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().values      # Wilder
    return out


class Bars:
    def __init__(self, t, end, o, h, l, c):
        self.t, self.end, self.o, self.h, self.l, self.c = t, end, o, h, l, c
        self.a = _atr(h, l, c)


def _ny_to_utc(shifted):
    x = pd.DatetimeIndex(shifted) - pd.Timedelta(hours=7)
    return x.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)


def make(m1, tf):
    if tf == "M1":
        key, dur = m1.t, pd.Timedelta("1min")
    elif tf == "H4":                                   # ニューヨーク17時から4時間ごと(AI)
        key = (m1.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)).dt.floor("4h")
        dur = pd.Timedelta("4h")
    else:
        freq = dict(M5="5min", M15="15min", H1="1h")[tf]
        key, dur = m1.t.dt.floor(freq), pd.Timedelta(freq)
    g = m1.groupby(key, sort=True).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    if tf == "H4":
        t, end = _ny_to_utc(g.index), _ny_to_utc(g.index + dur)
    else:
        t, end = pd.DatetimeIndex(g.index), pd.DatetimeIndex(g.index) + dur
    return Bars(t.values.astype("datetime64[ns]"), end.values.astype("datetime64[ns]"), *(g[x].values.astype(float) for x in "ohlc"))


def pivots(h, l, k):
    """(山の位置, 谷の位置)。位置 c の山谷は c+k の足が閉じてから使える。同じ高さは先の足。"""
    n = len(h)
    hi, lo = np.ones(n, bool), np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def states(b, k):
    """向き: 押し安値(戻り高値)を終値で割るまで同じ(M166、スライド6)。戻り値: (向き +1/-1/0, 向きが変わった足)。"""
    ph, pl = pivots(b.h, b.l, k)
    n = len(b.c)
    out, since = np.zeros(n, int), np.zeros(n, int)
    st, ext, flip, nh, nl = 0, 0, 0, 0, 0
    for i in range(n):
        while nh < len(ph) and ph[nh] + k <= i:
            nh += 1
        while nl < len(pl) and pl[nl] + k <= i:
            nl += 1
        if st == 0:
            if nh and b.c[i] > b.h[ph[nh - 1]]:
                st, ext, flip = 1, i, i
            elif nl and b.c[i] < b.l[pl[nl - 1]]:
                st, ext, flip = -1, i, i
        elif st == 1:
            if b.h[i] > b.h[ext]:
                ext = i
            x = np.searchsorted(pl[:nl], ext) - 1
            if x >= 0 and b.c[i] < b.l[pl[x]]:
                st, ext, flip = -1, ext + int(np.argmin(b.l[ext:i + 1])), i
        else:
            if b.l[i] < b.l[ext]:
                ext = i
            x = np.searchsorted(ph[:nh], ext) - 1
            if x >= 0 and b.c[i] > b.h[ph[x]]:
                st, ext, flip = 1, ext + int(np.argmax(b.h[ext:i + 1])), i
        out[i], since[i] = st, flip
    return out, since


def mirror(b, s):
    if s > 0:
        return b
    m = Bars.__new__(Bars)
    m.t, m.end, m.o, m.h, m.l, m.c, m.a = b.t, b.end, -b.o, -b.l, -b.h, -b.c, b.a
    return m


class Market:
    """1通貨の足。足と向きは一度だけ作る。"""

    def __init__(self, pair="USDJPY", cut=None):
        self.pair = pair
        self.m1 = read_m1(pair, cut)
        self.m1t = self.m1.t.values.astype("datetime64[ns]")
        self.m1h, self.m1l = self.m1.h.values, self.m1.l.values
        self._bars, self._st = {}, {}

    def bars(self, tf):
        if tf not in self._bars:
            self._bars[tf] = make(self.m1, tf)
        return self._bars[tf]

    def state(self, tf, k):
        if (tf, k) not in self._st:
            self._st[tf, k] = states(self.bars(tf), k)
        return self._st[tf, k]

    def trading_days(self):
        d = pd.DatetimeIndex(self.bars("M15").t)
        d = d[d >= COUNT_FROM]
        day = (d.tz_localize("UTC").tz_convert("America/New_York") + pd.Timedelta(hours=7)).date
        return int(sum(1 for x in pd.unique(day) if x.weekday() < 5))

    def low_minute(self, b, i, s):
        """足 i の中で、底(売りは天井)を付けた1分足の時刻。足の組をまたいで同じ機会を1つにするため。"""
        x, y = np.searchsorted(self.m1t, [b.t[i], b.end[i]])
        k = np.argmin(self.m1l[x:y]) if s > 0 else np.argmax(self.m1h[x:y])
        return pd.Timestamp(self.m1t[x + int(k)])


class Scan:
    """足の組・向き1つぶん。"""

    def __init__(self, mk, htf, ltf, s, p):
        self.mk, self.s, self.p = mk, s, p
        self.name = f"{htf}>{ltf}"
        self.Hb, self.Lb = mk.bars(htf), mk.bars(ltf)
        H, L = self.H, self.L = mirror(self.Hb, s), mirror(self.Lb, s)
        st, self.flip = mk.state(htf, p["kd"])
        self.st = st * s
        self.lst = mk.state(ltf, p["kd"])[0] * s          # 下の足のダウの向き(記録だけ。スライド20)
        self.hph, self.hpl = pivots(H.h, H.l, p["kd"])
        self.ph, self.pl = pivots(L.h, L.l, p["kp"])
        self.isph, self.ispl = np.zeros(len(L.c), bool), np.zeros(len(L.c), bool)
        self.isph[self.ph] = True
        self.ispl[self.pl] = True
        self.j = np.searchsorted(H.end, L.end, side="right") - 1          # 判断の時までに閉じた上の足
        self.ha, self.hb = np.searchsorted(L.t, H.t), np.searchsorted(L.t, H.end)
        self.own = np.searchsorted(H.t, L.t, side="right") - 1             # その下の足が入る上の足
        self._tops()

    def _tops(self):
        """下の足 t ごとに、押しが始まる高値の足 top[t] と、その後の一番安い足 low[t]。"""
        H, L, p, k = self.H, self.L, self.p, self.p["kd"]
        n = len(L.c)
        self.top, self.low = np.full(n, -1), np.full(n, -1)
        prevj, base, form, top, low, nh = -2, -1, -1, -1, -1, 0
        for t in range(n):
            j = int(self.j[t])
            if j != prevj:
                prevj, base, form = j, -1, -1
                while nh < len(self.hph) and self.hph[nh] + k <= j:
                    nh += 1
                if j >= 0 and nh:
                    first = int(self.hph[nh - 1]) if p["top"] == "swing" else int(self.flip[j])
                    hj = first + int(np.argmax(H.h[first:j + 1]))
                    x, y = self.ha[hj], self.hb[hj]
                    if y > x:
                        base = x + int(np.argmax(L.h[x:y]))
                    s0 = int(self.hb[j])
                    if base >= 0 and s0 <= t:
                        form = s0 + int(np.argmax(L.h[s0:t + 1]))
            elif base >= 0 and t >= self.hb[j] and (form < 0 or L.h[t] > L.h[form]):
                form = t
            if base < 0:
                top = -1
                continue
            new = form if form >= 0 and L.h[form] > L.h[base] else base
            if new != top:
                top = new
                low = top + 1 + int(np.argmin(L.l[top + 1:t + 1])) if t > top else -1
            elif t > top and (low < 0 or L.l[t] < L.l[low]):
                low = t
            self.top[t], self.low[t] = top, low

    def cont(self, t):
        """抜けの次の足が、同じ向きの色で、抜けた足の終値より先で閉じたか(K28)。"""
        L = self.L
        return t + 1 < len(L.c) and L.c[t + 1] > L.c[t] and L.c[t + 1] > L.o[t + 1]

    def breaks_at(self, t, line):
        L, m = self.L, self.p["margin"]
        return L.c[t] > line(t) + m * L.a[t] and L.c[t - 1] <= line(t - 1) + m * L.a[t - 1]

    def broke_before(self, first, t, line):
        L, m = self.L, self.p["margin"]
        u = np.arange(first + 1, t)
        if not len(u):
            return False
        over = L.c[u] > line(u) + m * L.a[u]
        if self.p["nextbar"]:
            over &= (L.c[u + 1] > L.c[u]) & (L.c[u + 1] > L.o[u + 1])
        return bool(over.any())

    # ------------------------------------------------------------ 型(判断の足 t で首を抜けた物)
    def double_bottoms(self, t, top, low):
        L, p, kp = self.L, self.p, self.p["kp"]
        ph = self.ph[np.searchsorted(self.ph, top, side="right"):np.searchsorted(self.ph, t - kp, side="right")]
        if not len(ph):
            return
        m = p["margin"]
        ph = ph[(L.c[t] > L.h[ph] + m * L.a[t]) & (L.c[t - 1] <= L.h[ph] + m * L.a[t - 1])]
        for N in ph[::-1]:
            N = int(N)
            if N + 1 >= t:
                continue
            level = L.h[N]
            R = N + 1 + int(np.argmin(L.l[N + 1:t]))
            if L.l[t] < L.l[R] or (p["rswing"] and not (self.ispl[R] and R + kp <= t)):
                continue
            line = lambda i, v=level: v + 0 * i
            pl = self.pl[np.searchsorted(self.pl, top, side="right"):np.searchsorted(self.pl, N)]
            for A in pl[::-1]:
                A = int(A)
                if L.h[A + 1:t].max() > level:              # 首は型の中で一番高い所(抜けの足の前まで)
                    break
                if L.l[A] > L.l[A:N + 1].min() or abs(L.l[A] - L.l[R]) > p["tol"] * L.a[R]:
                    continue
                bottom = min(L.l[A], L.l[R])
                if p["atlow"] and bottom > L.l[low]:
                    continue
                if self.own[A] - self.own[top] < p["gap"] or t - R > p["ext"] * (R - A):
                    continue
                if self.broke_before(N, t, line):
                    break
                yield dict(pattern="DB", line=line, pts=dict(A=A, N=N, R=R), bottom=bottom, stop_ref=bottom,
                           height=level - bottom, width=R - A)
                return

    def inverse_hs(self, t, top, low):
        L, p, kp = self.L, self.p, self.p["kp"]
        upto = np.searchsorted(self.ph, t - kp, side="right")
        N2s = self.ph[np.searchsorted(self.ph, top, side="right"):upto][-10:]
        if not len(N2s):
            return
        lows = self.pl[np.searchsorted(self.pl, top, side="right"):np.searchsorted(self.pl, t - kp, side="right")]
        heads = [low] if p["atlow"] else list(lows[-6:])
        for N2 in N2s[::-1]:
            N2 = int(N2)
            if N2 + 1 >= t:
                continue
            R = N2 + 1 + int(np.argmin(L.l[N2 + 1:t]))          # 右肩 = 首2の後の一番安い所
            if L.l[t] < L.l[R] or (p["rswing"] and not (self.ispl[R] and R + kp <= t)):
                continue
            for Hd in heads:
                Hd = int(Hd)
                if not (Hd < N2 and self.ispl[Hd]) or L.h[Hd:t].max() > L.h[N2]:      # 首2は頭より後で一番高い所
                    continue
                if not L.l[Hd] < L.l[R] - p["head"] * L.a[R] or L.l[Hd] > L.l[Hd:N2 + 1].min():
                    continue
                for A in lows[:np.searchsorted(lows, Hd)][::-1][:10]:
                    A = int(A)
                    N1 = A + int(np.argmax(L.h[A:Hd + 1]))
                    if not (A < N1 < Hd) or not self.isph[N1]:
                        continue
                    if L.l[A] > L.l[A:N1 + 1].min() or not L.l[Hd] < L.l[A] - p["head"] * L.a[A]:
                        continue
                    if min(L.h[N1], L.h[N2]) <= max(L.l[A], L.l[R]):      # 両肩の先は首の線より頭の側(スライド8の絵)
                        continue
                    if self.own[A] - self.own[top] < p["gap"] or t - R > p["ext"] * (R - A):
                        continue
                    slope = (L.h[N2] - L.h[N1]) / (N2 - N1)
                    line = lambda i, y=L.h[N1], x=N1, g=slope: y + g * (i - x)
                    if not self.breaks_at(t, line):
                        continue
                    if not (line(A) > L.l[A] and line(R) > L.l[R]) or self.broke_before(N2, t, line):
                        continue
                    yield dict(pattern="IHS", line=line, pts=dict(A=A, N=N1, Hd=Hd, N2=N2, R=R), bottom=L.l[Hd],
                               stop_ref=L.l[R], height=line(Hd) - L.l[Hd], width=R - A)
                    return

    # ------------------------------------------------------------ 継続の型(スライド7: 旗・上が平らな三角)
    def continuation(self, t, top, low):
        L, p, kp = self.L, self.p, self.p["kp"]
        hs = self.ph[np.searchsorted(self.ph, top):np.searchsorted(self.ph, t - kp, side="right")]
        ls = self.pl[np.searchsorted(self.pl, top, side="right"):np.searchsorted(self.pl, t - kp, side="right")]
        hs = np.unique(np.r_[top, hs]) if top < t - kp else hs       # 押しの始まりの高値も線の点にする(AI)
        if len(hs) < 2 or len(ls) < 2:
            return
        x1, x2 = int(hs[-2]), int(hs[-1])
        y2 = int(ls[-1])
        before = ls[ls < x2]
        if not len(before):
            return
        y1 = int(before[-1])
        if not (x1 < y1 < x2 < y2):
            return
        tol = p["tol"] * L.a[t]
        up = (L.h[x2] - L.h[x1]) / (x2 - x1)
        dn = (L.l[y2] - L.l[y1]) / (y2 - y1)
        line = lambda i: L.h[x1] + up * (i - x1)
        under = lambda i: L.l[y1] + dn * (i - y1)
        dhi, dlo = L.h[x2] - L.h[x1], L.l[y2] - L.l[y1]
        w0, w1 = line(x1) - under(x1), line(y2) - under(y2)
        if w0 <= 0 or w1 <= 0:
            return
        if abs(dhi) <= tol and dlo > tol:
            kind = "TRI"
        elif dhi < -tol and dlo < -tol and 0.7 <= w1 / w0 <= 1.3:
            kind = "FLAG"
        else:
            return
        if t - y2 > p["ext"] * (y2 - x1) or not self.breaks_at(t, line):
            return
        span = np.arange(x1, t)
        if (L.c[span] > line(span) + p["margin"] * L.a[span]).any() and self.broke_before(x2, t, line):
            return
        if (L.h[x1:y2 + 1] > line(np.arange(x1, y2 + 1)) + tol).any() or (L.c[y1:t + 1] < under(np.arange(y1, t + 1)) - p["margin"] * L.a[y1:t + 1]).any():
            return
        floor = min(under(t), L.l[y2:t + 1].min())
        yield dict(pattern=kind, line=line, pts=dict(A=x1, N=x2, B1=y1, R=y2), bottom=L.l[y1:t + 1].min(),
                   stop_ref=floor, height=None, width=y2 - x1)

    # ------------------------------------------------------------ 行を作る
    def row(self, e, hit, top, low, etype, t_break):
        """判断の足 e の終値で入る行。損切りはスライド19(と M164)、利確はスライド8と、近い反対側の山。"""
        L, H, p, s = self.L, self.H, self.p, self.s
        entry, stop = L.c[e], hit["stop_ref"] - p["buf"] * L.a[e]
        if not entry > stop or (L.l[hit["pts"]["R"] + 1:e + 1] <= stop).any():
            return None
        risk = entry - stop
        line_t = hit["line"](t_break)
        ta = line_t + hit["height"] if hit["height"] is not None else np.nan          # スライド8: 型の高さを首から
        j = int(self.j[e])
        hh = self.hph[(self.hph + p["kd"] <= j) & (self.hph >= j - p["near"])]
        peak = L.h[top]
        cand = [x for x in (*H.h[hh], peak) if x > entry]
        tb = min(cand) if cand else np.nan                                           # 近い反対側の山(K57)
        tc = peak if peak > entry else np.nan                                        # 直近の高値(M162 Q7)
        rr = lambda x: (x - entry) / risk if x == x else np.nan
        # 上の足の波の戻り(記録だけ。フィボは条件にしない)
        hj = int(self.own[top])
        first = max(0, hj - p["wave"] + 1)
        big0 = H.l[first:hj + 1].min()
        before = self.hpl[self.hpl < hj]
        last0 = H.l[before[-1]:hj + 1].min() if len(before) else np.nan
        pb = L.l[low]
        ret = lambda a0: (peak - pb) / (peak - a0) if a0 == a0 and peak > a0 else np.nan
        mk, Lb = self.mk, self.Lb
        ts = lambda i: str(pd.Timestamp(Lb.end[i]))
        val = lambda v: round(float(s * v), 5) if v == v else np.nan
        r = dict(pair=mk.pair, ladder=self.name, side="long" if s > 0 else "short", etype=etype, pattern=hit["pattern"],
                 time=ts(e), i=int(e), break_i=int(t_break), entry=val(entry), stop=val(stop), neck=val(line_t),
                 bottom=val(hit["bottom"]), target_height=val(ta), target_near=val(tb), target_top=val(tc),
                 rr_height=round(float(rr(ta)), 3), rr_near=round(float(rr(tb)), 3), rr_top=round(float(rr(tc)), 3),
                 risk_atr=round(float(risk / L.a[e]), 3), top_price=val(peak), top_i=int(top), low_i=int(low),
                 opp=str(mk.low_minute(Lb, low, s)), htf_bars_since_top=int(self.own[e] - self.own[top]),
                 retrace_big=round(float(ret(big0)), 3), retrace_last=round(float(ret(last0)), 3),
                 ltf_dow_same=int(self.lst[e] == 1), atr=float(L.a[e]), stop_ref=val(hit["stop_ref"]),
                 neck_slope_atr=round(float((L.h[hit["pts"]["N2"]] - L.h[hit["pts"]["N"]]) / L.a[e]), 3) if hit["pattern"] == "IHS" else 0.0)
        for k, v in hit["pts"].items():
            r["p_" + k] = int(v)
        return r

    def run(self, kind="reversal"):
        L, p = self.L, self.p
        first = int(np.searchsorted(L.t, np.datetime64(COUNT_FROM)))
        step = 1 if p["nextbar"] else 0
        rows, breaks = [], []
        finders = (self.inverse_hs, self.double_bottoms) if kind == "reversal" else (self.continuation,)
        for t in range(max(first, 1), len(L.c) - step):
            top, low = int(self.top[t]), int(self.low[t])
            e = t + step
            if top < 0 or low < 0 or self.st[self.j[e]] != 1 or not L.a[t] > 0:
                continue
            if step and not self.cont(t):
                continue
            for find in finders:
                hit = next(iter(find(t, top, low)), None)
                if hit:
                    r = self.row(e, hit, top, low, 1, t)
                    if r:
                        rows.append(r)
                        breaks.append((t, e, hit, top, low))
                    break                                     # 同じ足は1件(逆三尊を先に見る)
        return rows, breaks

    def returns(self, breaks):
        """入り方②: 抜けた後に首から離れ、首の近くへ戻って、向きの色で反発した足の終値(スライド8・9)。型1つに1回。"""
        L, p = self.L, self.p
        rows = []
        for t, e, hit, top, low in breaks:
            line, R = hit["line"], hit["pts"]["R"]
            stop0 = hit["stop_ref"] - p["buf"] * L.a[e]
            left = False
            limit = t + int(max(p["ext"] * hit["width"], 1)) if p["ext"] < 1e8 else len(L.c)
            for u in range(t + 1, min(limit + 1, len(L.c))):
                lv, a = line(u), L.a[u]
                if L.l[u] <= stop0 or L.c[u] < lv - p["margin"] * a or L.h[u] > L.h[top] or self.st[self.j[u]] != 1:
                    break
                if left and L.l[u] <= lv + p["touch"] * a and L.c[u] > lv and L.c[u] > L.o[u] and L.c[u] > L.c[u - 1]:
                    r = self.row(u, hit, top, low, 2, t)
                    if r:
                        rows.append(r)
                    break
                if L.l[u] > lv + p["away"] * a:
                    left = True
        return rows


def find(mk, pairs, params=None, kind="reversal"):
    """足の組ごとの入りの表(DataFrame)。同じ足の組・向き・入り方で同じ時刻は1件。"""
    p = dict(P, **(params or {}))
    rows = []
    for htf, ltf in pairs:
        for s in (1, -1):
            sc = Scan(mk, htf, ltf, s, p)
            one, breaks = sc.run(kind)
            rows += one + sc.returns(breaks)
    d = pd.DataFrame(rows)
    if len(d):
        d = d.sort_values(["time", "ladder", "etype"]).drop_duplicates(["ladder", "side", "etype", "time"]).reset_index(drop=True)
    return d


def opportunities(d):
    """同じ向き・同じ押しの底(底を付けた1分足の時刻)を1つの機会にする。"""
    return d[["side", "opp"]].drop_duplicates().shape[0] if len(d) else 0
