"""所有者の元のスライド(1つ目、20枚)の「5つの根拠」(18枚目)と「6項目の確認」(20枚目)。観測だけ。

成績は計算しない。どの値も、判断の足(終値が確定した足)までのデータだけで決まる。
利確・損切りに後で届いたかは、どこでも調べない。値は全部 ASSUMPTIONS.csv に書いた(根拠の無い物は AI の仮定)。
データ: data/ohlc/fxcm_m1 の 2022-01-01 から 2025-07-01 の前まで(読む時に日付で切る)。
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DATA = REPO / "data/ohlc/fxcm_m1"
START, END = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")

# 値(ASSUMPTIONS.csv と同じ)
BASE = dict(k=5,          # 山と谷 左右の本数(所有者 M166)
            tol=0.3,      # 「届いた・触れた」の幅(ATR 倍)
            ema=25,       # 18枚目「25 EMA」
            w=5,          # 「1点」= 直近 w 本の中の一番の端
            look=250,     # 線を探す本数
            div=60,       # ダイバージェンスの前の谷を探す本数
            macd=(12, 26, 9),   # 16枚目 12程度・26程度。9 は AI
            pin=2.0,      # 下ひげ ÷ 実体
            big=1.0,      # 大きい陽線の実体(ATR 倍)
            pa="pin,engulf,big",
            osc="div",    # 18枚目 = ダイバージェンス。"cross" は16枚目
            atr=14, rsi=14, stop=0.5)
MINUTES = dict(M1=1, M5=5, M15=15, M30=30, H1=60, H4=240)


def load_m1(pair="USDJPY", cut=None):
    """1分足(bid)。cut があれば、その時刻より前に始まる足だけ(打ち切り試験)。"""
    parts = []
    for year in range(START.year, END.year + 1):
        d = pd.read_csv(DATA / f"{pair}_m1_{year}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= START) & (d.t < END)])
    d = pd.concat(parts).rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))
    d = d.sort_values("t").reset_index(drop=True)
    return d[d.t < pd.Timestamp(cut)].reset_index(drop=True) if cut is not None else d


def atr(h, l, c, n):
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = np.full(len(c), np.nan)
    if len(c) >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, len(c)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def bars(m1, tf):
    """t = 足の始まり、end = 足が確定する時刻。4時間足はニューヨーク17時区切り。"""
    if tf == "M1":
        key, t = m1.t, None
    elif tf == "H4":
        local = m1.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
        key = local.dt.floor("4h")
    else:
        key = m1.t.dt.floor(f"{MINUTES[tf]}min")
    g = m1.groupby(key, sort=True)
    d = pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last()))
    s = pd.DatetimeIndex(d.index)
    e = s + pd.Timedelta(minutes=MINUTES[tf])
    if tf == "H4":
        def utc(x):
            return (x - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        s, e = utc(s), utc(e)
    d = d.reset_index(drop=True)
    d.insert(0, "t", s.values)
    d["end"] = e.values
    return d


def pivot_flags(h, l, k):
    """位置 j が山(谷)か。使えるのは j+k の足が確定してから。同じ高さは先の足。"""
    n = len(h)
    hi, lo = np.ones(n, bool), np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return hi, lo


def dow(d, k):
    """向き(+1/-1/0)と、その向きの端の足。6枚目 + 所有者 M166: 押し安値(戻り高値)を終値で割るまで同じ。
    small_wave/code/structure.py の push_states と同じ決め方(1分足での山谷の順の直しは無し)。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l, k)
    seq, st, ext = [], 0, -1
    out, exts = np.zeros(len(d), int), np.full(len(d), -1)
    lows, highs = [], []
    for i in range(len(d)):
        j = i - k
        if j >= 0 and (hi[j] or lo[j]):
            for kind, flag, price in (("H", hi, h), ("L", lo, l)):
                if not flag[j]:
                    continue
                if seq and seq[-1][0] == kind:
                    if (price[j] > seq[-1][2]) if kind == "H" else (price[j] < seq[-1][2]):
                        seq[-1] = (kind, j, price[j])
                else:
                    seq.append((kind, j, price[j]))
            del seq[:-200]
            highs = [p[1] for p in seq if p[0] == "H"]
            lows = [p[1] for p in seq if p[0] == "L"]
        if st == 0:
            up = highs and c[i] > h[highs[-1]]
            dn = lows and c[i] < l[lows[-1]]
            if up or dn:
                st, ext = (1 if up else -1), i
        elif st == 1:
            if h[i] > h[ext]:
                ext = i
            p = next((x for x in reversed(lows) if x < ext), None)
            if p is not None and c[i] < l[p]:
                st, ext = -1, ext + int(np.argmin(l[ext:i + 1]))
        else:
            if l[i] < l[ext]:
                ext = i
            p = next((x for x in reversed(highs) if x < ext), None)
            if p is not None and c[i] > h[p]:
                st, ext = 1, ext + int(np.argmax(h[ext:i + 1]))
        out[i] = st
        exts[i] = ext if st else -1
    return out, exts


class Side:
    """入る足を「買いの向き」にそろえた配列。s=-1 は値段の符号を反対にする。"""

    def __init__(self, d, s, P):
        o, h, l, c = d.o.values, d.h.values, d.l.values, d.c.values
        if s < 0:
            o, h, l, c = -o, -l, -h, -c
        self.s, self.o, self.h, self.l, self.c = s, o, h, l, c
        self.t, self.end = d.t.values, d.end.values
        self.a = atr(h, l, c, P["atr"])
        cs = pd.Series(c)
        self.ema = cs.ewm(span=P["ema"], adjust=False).mean().values
        f, sl, sg = P["macd"]
        self.macd = (cs.ewm(span=f, adjust=False).mean() - cs.ewm(span=sl, adjust=False).mean()).values
        self.sig = pd.Series(self.macd).ewm(span=sg, adjust=False).mean().values
        diff = cs.diff()
        up = diff.clip(lower=0).ewm(alpha=1 / P["rsi"], adjust=False).mean()
        dn = (-diff).clip(lower=0).ewm(alpha=1 / P["rsi"], adjust=False).mean()
        self.rsi = (100 * up / (up + dn)).values
        hi, lo = pivot_flags(h, l, P["k"])
        self.sh, self.sl = np.nonzero(hi)[0], np.nonzero(lo)[0]
        # 山 q の後(確定してから)で、最初に終値がその値段を超えた足
        self.broke = np.full(len(self.sh), len(c))
        for n, q in enumerate(self.sh):
            j = q + P["k"] + 1
            step = 256
            while j < len(c):
                over = np.nonzero(c[j:j + step] > h[q])[0]
                if len(over):
                    self.broke[n] = j + over[0]
                    break
                j += step
                step *= 2


class Book:
    def __init__(self, m1, P=BASE):
        self.m1, self.P = m1, P
        self._b, self._side, self._dow = {}, {}, {}

    def bar(self, tf):
        if tf not in self._b:
            self._b[tf] = bars(self.m1, tf)
        return self._b[tf]

    def side(self, tf, s, P=None):
        P = P or self.P
        key = (tf, s, P["ema"], P["k"], P["macd"], P["atr"], P["rsi"])
        if key not in self._side:
            self._side[key] = Side(self.bar(tf), s, P)
        return self._side[key]

    def dow(self, tf):
        if tf not in self._dow:
            self._dow[tf] = dow(self.bar(tf), self.P["k"])
        return self._dow[tf]

    def closed(self, tf, T):
        return int(np.searchsorted(self.bar(tf).end.values, T, side="right"))

    def state(self, tf, T):
        n = self.closed(tf, T)
        return int(self.dow(tf)[0][n - 1]) if n else 0


def flip_line(D, p, i, P):
    """9枚目・18枚目: 抜かれた前の山(抵抗)まで戻って支えられる。戻り値 (値段, 山の足, 抜けた足) / None。"""
    tol = P["tol"] * D.a[i]
    a, b = np.searchsorted(D.sh, [p - P["look"], p - P["k"]])
    best = None
    for n in range(a, b):
        q, brk = D.sh[n], D.broke[n]
        level = D.h[q]
        if brk >= p or abs(D.l[p] - level) > tol or D.c[i] <= level:
            continue
        if D.c[brk:i + 1].min() < level - tol:
            continue
        if best is None or abs(D.l[p] - level) < abs(D.l[p] - best[0]):
            best = (float(level), int(q), int(brk))
    return best


def other_lines(D, p, i, P):
    """20枚目の2項目目: 水平線(前の谷)か、斜めの支え線(確定した直近の2つの谷を結ぶ上向きの線)。"""
    tol = P["tol"] * D.a[i]
    level = None
    a, b = np.searchsorted(D.sl, [p - P["look"], p - P["k"]])
    for n in range(b - 1, a - 1, -1):
        q = D.sl[n]
        v = D.l[q]
        if abs(D.l[p] - v) <= tol and D.c[i] > v and D.c[q:i + 1].min() >= v - tol:
            level = (float(v), int(q))
            break
    slope = None
    if b - a >= 2:
        q1, q2 = int(D.sl[b - 2]), int(D.sl[b - 1])
        if D.l[q2] > D.l[q1]:
            m = (D.l[q2] - D.l[q1]) / (q2 - q1)
            line = D.l[q2] + m * (np.arange(q2, i + 1) - q2)
            if abs(D.l[p] - line[p - q2]) <= tol and D.c[i] > line[-1] and (D.c[q2:i + 1] - line).min() >= -tol:
                slope = (q1, q2)
    return level, slope


def candle(D, j, P):
    """3枚目・4枚目の足の形(足 j と j-1 だけで決まる)。"""
    o, h, l, c = D.o[j], D.h[j], D.l[j], D.c[j]
    po, pc = D.o[j - 1], D.c[j - 1]
    body, up, down = abs(c - o), h - max(o, c), min(o, c) - l
    found = []
    if down >= P["pin"] * body and down > up:
        found.append("pin")
    if c > o and pc < po and o <= pc and c >= po and body > po - pc:
        found.append("engulf")
    if c > o and body >= P["big"] * D.a[j]:
        found.append("big")
    return [x for x in found if x in P["pa"].split(",")]


def price_action(D, p, i, P):
    """支えの上の反転の足: 端の足 p、その次の足、または判断の足 i(安値が端の近くの時だけ)。戻り値 (足, 形) / None。"""
    tol = P["tol"] * D.a[i]
    for j, ok in ((p, None), (p + 1, ("engulf", "big")), (i, None)):
        if j > i or (j == i and D.l[i] > D.l[p] + tol):
            continue
        for kind in candle(D, j, P):
            if ok is None or kind in ok:
                return int(j), kind
    return None


def ma_touch(D, p, i, P):
    """12枚目・18枚目: 上向きの 25EMA に上から近づき、触れて、反発した。"""
    tol = P["tol"] * D.a[i]
    w = P["w"]
    return bool(D.ema[i] > D.ema[i - 1] and D.l[p] <= D.ema[p] + tol and D.c[i] > D.ema[i] and (D.l[p - w:p] > D.ema[p - w:p]).any())


def oscillator(D, p, i, P):
    """15枚目・18枚目: 価格は安値を切り下げ、MACD 線は切り上げ。戻り値 (ある, 前の谷)。cross は16枚目の別の読み。"""
    if P["osc"] == "cross":
        above = D.macd[p - 1:i + 1] > D.sig[p - 1:i + 1]
        return bool((above[1:] & ~above[:-1]).any()), None
    b = np.searchsorted(D.sl, p - P["k"])
    if not b:
        return False, None
    q = int(D.sl[b - 1])
    if p - q > P["div"]:
        return False, None
    return bool(D.l[p] < D.l[q] and D.macd[p] > D.macd[q]), q


def grounds(D, p, i, P):
    """18枚目の2〜5番目(ダウは別に見る)。p = 支えを試した端の足、i = 判断の足。"""
    flip = flip_line(D, p, i, P)
    level, slope = other_lines(D, p, i, P)
    pa = price_action(D, p, i, P)
    osc, q = oscillator(D, p, i, P)
    return dict(g2_flip=flip is not None, g3_ma=ma_touch(D, p, i, P), g4_osc=osc, g5_pa=pa is not None,
                c2_line=flip is not None or level is not None or slope is not None,
                c4_ma=bool(D.ema[i] > D.ema[i - 1] and D.c[i] > D.ema[i]),
                flip=flip, level=level, slope=slope, pa=pa, div_q=q)


def calendar(m1):
    """round55/code/tables.py と同じ数え方: 1分足が600本以上ある日。"""
    c = m1.t.dt.normalize().value_counts()
    d = pd.DatetimeIndex(sorted(c[c >= 600].index))
    return len(d), len(set((d - pd.to_timedelta(d.weekday, unit="D")).strftime("%Y-%m-%d")))
