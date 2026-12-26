"""round32 手順5・6: 資料の必須の決まり(小さい版に読み替え)と、資料が許す利確の置き場所。
どの値も判断の足まで(予定表の先の予定だけは、前から決まっている物として見る)。成績は計算しない。
読み替えた数字で資料に無い物は「AIの仮定」。"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import s32 as Z

W, F, B = Z.W, Z.F, Z.B
PERIOD = 250            # 線を引く期間(大きい版と同じ250本。AIの仮定)


def mirror(d, s):
    if s > 0:
        return d
    m = d.copy()
    m["o"], m["h"], m["l"], m["c"] = -d.o, -d.l, -d.h, -d.c
    return m


def swings(h, l, k=3):
    hi, lo = Z.W.pivot_flags(h, l, k)
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def slanted(d, role):
    """所有者の決まりの斜めの線(端の2点は20本以上、間のタッチ2回以上。幅 ATR×0.3 は AIの仮定)。一番急な1本。"""
    n = len(d)
    price = d.l.values if role == "support" else d.h.values
    hs, ls = swings(d.h.values, d.l.values)
    piv = ls if role == "support" else hs
    anchor = int(np.argmin(price) if role == "support" else np.argmax(price))
    tol, out = 0.3 * d.atr.values[n - 1], []
    for b in piv[piv >= anchor + 20]:
        slope = (price[b] - price[anchor]) / (b - anchor)
        tj = piv[(piv > anchor) & (piv != b)]
        if (np.abs(price[tj] - (price[anchor] + slope * (tj - anchor))) <= tol).sum() >= 2:
            out.append((slope, -int(b), anchor, price[anchor]))
    if not out:
        return None
    slope, _, a, ya = max(out, key=lambda x: (abs(x[0]), x[1]))
    return slope, ya + slope * (n - 1 - a)          # 傾き、今の足での値


def flips(d):
    """天井が床に変わった線(2回抑え→ATR×1抜け→触れて上で閉じる。幅 ATR×0.5 は AIの仮定)。帯の一覧。"""
    n = len(d)
    l, h, c, atr = d.l.values, d.h.values, d.c.values, d.atr.values
    hs = swings(h, l)[0]
    out = []
    for x, a in enumerate(hs):
        for b in hs[x + 1:]:
            if not abs(h[a] - h[b]) <= 0.5 * atr[min(b + 3, n - 1)]:
                continue
            zlo, zhi = min(h[a], h[b]), max(h[a], h[b])
            if (c[a:b + 1] > zhi).any():
                continue
            broke = np.nonzero(c[b + 1:n] >= zhi + atr[b + 1:n])[0]
            if not len(broke):
                continue
            m = b + 1 + int(broke[0])
            if (c[m + 1:n] < zlo).any():
                continue
            if ((l[m + 1:n] <= zhi + 0.5 * atr[m + 1:n]) & (l[m + 1:n] >= zlo - 0.5 * atr[m + 1:n]) & (c[m + 1:n] > zhi)).any():
                out.append((zlo, zhi))
    return out


def candle(o, h, l, c, a, i):
    po, pc = o[i - 1], c[i - 1]
    body, up, down = abs(c[i] - o[i]), h[i] - max(o[i], c[i]), min(o[i], c[i]) - l[i]
    pin = down >= 2 * body and down > up
    engulf = c[i] > o[i] and pc < po and min(o[i], c[i]) <= min(po, pc) and max(o[i], c[i]) >= max(po, pc) and body > abs(pc - po)
    big = c[i] > o[i] and body >= 2 * a[i]
    return bool(pin or engulf or big)


class Ctx:
    def __init__(self, K):
        self.K, bars, P = K, K.bars, K.P
        self.states = {tf: F.dow_states(bars[tf], P.k_htf) for tf in ("D", "W")}
        cal = pd.read_csv(Z.ROOT / "round29/calendar.csv", encoding="utf-8-sig", keep_default_na=False)
        cal = cal[cal.event.isin(Z.CAL_TYPES) & (cal.time_utc != "")]
        self.ev = np.sort(pd.to_datetime(cal.date_utc + " " + cal.time_utc).values)
        self.ind = {}
        for tf in ("M5", "M15"):
            c = bars[tf].c
            ma = c.rolling(20).mean()
            macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
            hist = macd - macd.ewm(span=9, adjust=False).mean()
            self.ind[tf] = (np.sign(ma.diff().values), np.sign(macd.values), np.sign(hist.diff().values))
        self.cache = {}

    def closed(self, tf, T):
        return int(np.searchsorted(self.K.bars[tf].end.values, T, side="right"))

    def lines(self, s, tf, T):
        n = self.closed(tf, T)
        key = (s, tf, n)
        if key not in self.cache:
            d = mirror(self.K.bars[tf].iloc[max(0, n - PERIOD):n], s)
            sup, res = slanted(d, "support"), slanted(d, "resistance")
            conv = bool(sup and res and sup[0] > res[0] and sup[1] < d.c.values[-1] < res[1])
            hs, ls = swings(d.h.values, d.l.values)
            self.cache[key] = dict(sup=sup, conv=conv, prices=np.r_[d.h.values[hs], d.l.values[ls]], atr=d.atr.values[-1],
                                   highs=[(i, d.h.values[i]) for i in hs], c=d.c.values, d=d)
        return self.cache[key]

    def flip(self, s, T):
        x = self.lines(s, "H1", T)
        if "flip" not in x:
            x["flip"] = flips(x["d"])
        return x["flip"]

    def wall(self, s, T, entry):
        """日足・週足のまだ越えていない線と10円のキリ番のうち一番近い物(買いの向きの値段)。"""
        found = [(np.floor(entry / 10) + 1) * 10]
        for tf in ("D", "W"):
            n = self.closed(tf, T)
            if not n:
                continue
            close = s * self.K.bars[tf].c.values[:n]
            for kind, i, price in self.states[tf][1][n - 1]:
                p = s * price
                later = close[i + 1:]
                if p > entry and not ((later > p).any() if (kind == "H") == (s > 0) else (later < p).any()):
                    found.append(p)
        return min(found)

    def nearest_high(self, s, tf, T, entry):
        x = self.lines(s, tf, T)
        v = [p for i, p in x["highs"] if p > entry and not (x["c"][i + 1:] > p).any()]
        return min(v) if v else np.nan

    def features(self, r):
        K = self.K
        s = 1 if r["side"] == "long" else -1
        Ld = K.lad[r["ladder"]]
        X = Ld.X
        D = X.D[s]
        t, L, T = r["i"], r["low_i"], np.datetime64(pd.Timestamp(r["time"]))
        a = D.a[t]
        entry, stop, level = D.c[t], s * r["stop"], s * r["level"]
        start, end = s * r["wave_start"], s * r["wave_end"]
        o, h, l, c = D.o, D.h, D.l, D.c
        n4 = self.closed("H4", T)
        h4 = s * W.trend_of(X.C.zu[n4 - 1])[0] if n4 else 0
        h1n = self.closed("H1", T)
        h1 = s * W.trend_of(X.C.zw[h1n - 1])[0] if h1n else 0
        dw = {}
        for tf in ("D", "W"):
            n = self.closed(tf, T)
            st = self.states[tf][0][n - 1] if n else "unknown"
            dw[tf] = s * {"up": 1, "down": -1}.get(st, 0)
        # K03 / K05 / K06
        k03 = bool((np.abs((self.ev - T) / np.timedelta64(1, "m")) <= 60).any())
        real = s * entry
        k05 = bool(s > 0 and 158 <= real <= 162)
        def sharp(tf, k):
            n = self.closed(tf, T)
            d = K.bars[tf]
            rng = d.h.values[n - k:n] - d.l.values[n - k:n]
            return bool((rng >= 3 * d.atr.values[n - k - 1:n - 1]).any())
        k06 = sharp(Ld.entry, 4) or sharp("H1", 6) or sharp("H4", 3)
        wprice = self.wall(s, T, entry)
        wall = bool(wprice - entry <= 3 * a)
        h1x = self.lines(s, "H1", T)
        wall_h1 = bool(wprice - entry <= 3 * h1x["atr"])
        conv = bool(h1x["conv"] or self.lines(s, "M15", T)["conv"])
        # ため(小さい谷2つの切り上げ。判断の足より前)
        lo2 = Z.W.pivot_flags(h[max(0, t - 120):t], l[max(0, t - 120):t], 2)[1]
        q = np.nonzero(lo2)[0][-2:] + max(0, t - 120)
        buildup = bool(len(q) == 2 and l[q[1]] > l[q[0]])
        # 3つの根拠
        axis_a = r["retrace"] >= 0.5
        axis_c = any(zlo <= level + 0.5 * a and zhi >= min(l[L], l[r["ref_i"]]) - 0.5 * a for zlo, zhi in self.flip(s, T))
        sl = X.sl3b[s]
        prior = [int(i) for i in sl if r["end_i"] < i < L and i + 3 <= t]
        if r["form"] == "SH":
            axis_b = True                                       # 所有者 M162(フラッグ等も数える)
        elif r["form"] == "C3":
            axis_b = bool(abs(l[r["low3_i"]] - l[L]) <= 0.5 * a or any(l[i] > l[L] for i in prior))
        else:
            axis_b = any(i < r["a1"] and abs(l[i] - l[L]) <= 0.5 * a for i in prior)
        axes = int(axis_a) + int(axis_b) + int(axis_c)
        # ローソク足
        lo_px, hi_px = end - 0.618 * (end - start), end - 0.382 * (end - start)
        pts = {r["ref_i"], r["ref_i"] + 1, L, L + 1} | ({r["low3_i"], r["low3_i"] + 1} if r["low3_i"] >= 0 else set())
        reversal = any(i <= t and lo_px <= l[i] <= hi_px and candle(o, h, l, c, D.a, i) for i in pts)
        body = c[t] - o[t]
        confirm = bool(body >= a and not (h[t] - max(o[t], c[t])) > abs(body))
        against = bool((h[t] - max(o[t], c[t])) > abs(body))
        ms, zero, chg = self.ind[Ld.entry]
        ma = int(s * ms[t])
        osc = int(s * zero[t]) if zero[t] == chg[t] else 0
        sup = bool(h1x["sup"] and h1x["sup"][1] <= entry)
        strong = bool((np.abs(h1x["prices"] - stop) <= 0.5 * h1x["atr"]).sum() >= 3)
        line = bool(sup or axis_c or strong)
        five = int(h1 == 1) + int(line and not wall) + int(ma == 1) + int(osc == 1) + int(reversal or confirm)
        higher = [dw["W"], dw["D"], h4]
        eight = [(-1 if -1 in higher else 1), h1, (-1 if wall else int(line)), 1,
                 1 if (reversal or confirm) else (-1 if against else 0), int(np.sign(ma + osc)), 0, 1]
        return dict(k03=k03, k05=k05, k06=k06, wall=wall, wall_h1=wall_h1, conv=conv, buildup=buildup, h4=h4, h1=h1,
                    wk=dw["W"], dy=dw["D"], axis_a=bool(axis_a), axis_b=bool(axis_b), axis_c=bool(axis_c), axes=axes,
                    reversal=bool(reversal), confirm=confirm, five=five, line=line, six=bool(line and (reversal or confirm) and h1 == 1 and h4 != -1),
                    against=int(sum(v == -1 for v in eight)), wall_price=wprice)

    def next_bar(self, r):
        """K28: 抜けた次の足が入る向きの色で、抜けた足の終値より先で閉じたら、その足の終わりで入る。"""
        s = 1 if r["side"] == "long" else -1
        Ld = self.K.lad[r["ladder"]]
        D = Ld.X.D[s]
        t, n = r["i"], r["i"] + 1
        if n >= len(D.c) or not (D.c[n] > D.c[t] and D.c[n] > D.o[n]):
            return None
        entry, stop, end = D.c[n], D.l[r["ref_i"]] - B.STOP * D.a[n], s * r["wave_end"]
        if not entry > stop or (D.l[r["ref_i"] + 1:n + 1] <= stop).any() or (end - entry) / (entry - stop) < 2 - 1e-9:
            return None
        rv = lambda v: round(float(s * v), 3)
        return dict(r, i=n, time=str(pd.Timestamp(D.tend[n])), entry=rv(entry), stop=rv(stop),
                    stop_pips=round(float((entry - stop) * 100), 1), target_pips=round(float((end - entry) * 100), 1),
                    rr=round(float((end - entry) / (entry - stop)), 6), data_hole=Z.spans_hole(Ld, r["start_i"], n))

    def targets(self, r):
        """資料が許す利確の置き場所(買いの向きの値段)。どれを使うかは結果で選ばない。"""
        s = 1 if r["side"] == "long" else -1
        Ld = self.K.lad[r["ladder"]]
        D = Ld.X.D[s]
        t, T = r["i"], np.datetime64(pd.Timestamp(r["time"]))
        entry, level = D.c[t], s * r["level"]
        if r["form"] == "SH":
            hi_line = lambda i: D.h[r["s_i"]] + (D.h[r["b_i"]] - D.h[r["s_i"]]) / (r["b_i"] - r["s_i"]) * (i - r["s_i"])
            lo_line = lambda i: D.l[r["c1_i"]] + (D.l[r["c2_i"]] - D.l[r["c1_i"]]) / (r["c2_i"] - r["c1_i"]) * (i - r["c1_i"])
            height = hi_line(r["s_i"]) - lo_line(r["s_i"])
        else:
            height = level - D.l[r["low_i"]]
        return {"波の端(直近の高値・安値)": s * r["wave_end"], "型の値幅ぶん": level + height,
                "手前の1時間足の山(谷)": self.nearest_high(s, "H1", T, entry),
                "手前の4時間足の山(谷)": self.nearest_high(s, "H4", T, entry),
                "手前の日足・週足の線かキリ番": self.wall(s, T, entry)}


# 手順5の必須の決まり(True=残す)
REQUIRED = {
    "K03": ("指標の前後60分は入らない", lambda f: not f["k03"]),
    "K05": ("158〜162円では買わない", lambda f: not f["k05"]),
    "K06": ("急な値動きの最中は入らない", lambda f: not f["k06"]),
    "K08": ("週足・日足がはっきり逆なら入らない", lambda f: f["wk"] != -1 and f["dy"] != -1),
    "K10": ("すぐ先に大きな線かキリ番(10円)があれば入らない", lambda f: not f["wall"]),
    "K25": ("線が狭まる形の中では入らない", lambda f: not f["conv"]),
    "K27": ("抜けは、ため+4時間足が同じ向きの時だけ", lambda f: f["buildup"] and f["h4"] == 1),
    "K28": ("抜けた次の足も続いた時だけ(次の足で入る)", None),
    "K30": ("根拠が2つ以上の時だけ", lambda f: f["axes"] >= 2),
    "K40": ("帯の中で反転の足が出た時だけ", lambda f: f["reversal"]),
    "K49": ("5軸が3つ以上", lambda f: f["five"] >= 3),
    "K50": ("確認の質問(線が引ける・値動きあり)", lambda f: f["six"]),
}


def apply(ctx, rows, ids):
    out = []
    for r in rows:
        if "K28" in ids:
            r = ctx.next_bar(r)
            if r is None:
                continue
        if any(k != "K28" for k in ids):
            f = ctx.features(r)
            if not all(REQUIRED[k][1](f) for k in ids if k != "K28"):
                continue
        out.append(r)
    return out
