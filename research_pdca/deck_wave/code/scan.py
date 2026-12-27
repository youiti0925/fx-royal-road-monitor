"""入り方3つを別々に探す。(1)反転の型 (2)継続の型 (3)抜けた水平線に戻って反発。
値段は「買いの向き」で計算する(売りは上下を逆にする)。行には元の向きで書く。
どの値も判断の足の終わりまでのデータだけで決まる。勝ち負けも、後で利確・損切りに届いたかも計算しない。
指標は入るかどうかを決めない(CORE K44)。指標は記録の列だけ。
(1)(2) の型の探し方は deck_draft/zoom/code/zoom.py を写して直した物。"""
import numpy as np
import pandas as pd

import data as D
import filters as F

# 数字はここだけ(入らない決まりの数は filters.py)。根拠は ../ASSUMPTIONS.csv
P = dict(
    kd=5,          # 上の足の山谷 左右の本数(所有者 M166)
    kp=3,          # 型の山谷 左右の本数(AI)
    tol=0.5,       # 二番底の2つの底の差 ATR倍(CORE K34)
    head=0.5,      # 逆三尊の頭が両肩より低い幅 ATR倍(AI)
    margin=0.3,    # 抜けとみなす終値の幅 ATR倍(CORE K28)
    nextbar=1,     # 抜けの次の足が続く(CORE K28)
    gap=1,         # 左の底は、押しが始まる高値の上の足より何本後か(AI)
    atlow=0,       # 型に押しの一番安い所が入ることを求める(文には無い。絵(スライド5・7・17)はそう描いてある。切り替え)
    rpiv=2,        # 右肩(後の底)は左右 rpiv 本の確定した谷(doctrine 288行と micro(2-2))。0 は求めない(直す前)
    cont_split=1,  # 型の前の動きが入る向きでない旗・三角は別の組(スライド7)。0 は分けない(直す前)
    prior_k=1.0,   # 型の前の動き: 型の高さの何倍ぶん外から来たかで向きを決める(AI)
    lowfix=1,      # 押しの底は判断の足まで見る。0 は抜けの足まで(直す前)
    first=1,       # 最初の抜けだけ数える(AI)
    neckmax=1,     # 首は型の中で一番高い所(AI)
    headmin=1,     # 逆三尊の頭は、2つの首の間で一番安い所(スライド7・8の絵: 頭が一番先)。0 は求めない(直す前)
    leftlow=1,     # 左の底は首までで一番安い所(AI)
    rwait=1.0,     # 戻りを待つ長さ 型の幅の何倍(AI)
    finder="both", # 反転の型: 逆三尊を先に見て、同じ足は1件(AI)。"db" は二番底だけ(隠れる数を数える用)
    ext=1.0,       # 首の線を型の幅の何倍まで伸ばすか(AI)
    heads=6,       # 逆三尊の頭の候補にする直近の谷の数(AI。atlow=0 の時だけ)
    buf=0.5,       # 損切りを型の外に出す幅 ATR倍(所有者 M164)
    buf_atr="ltf", # その ATR は入る足か上の足か(AI)
    away=0.3,      # 型の戻り: 首から離れる ATR倍(AI)
    touch=0.3,     # 首・線に戻ったとみなす ATR倍(AI。入る足の ATR)
    near=100,      # 近い主要な反対の線を探す上の足の本数(AI)
    wave=250,      # 大きい波の始まりを探す上の足の本数(AI)
    m176=0,        # M176「買いを探す」の例外(切り替え)
    wave_limit=0.786,  # M176 の例外をやめる戻り(doctrine。読みは AI)
    # (3) 水平の線
    lk=5,          # 線の山 左右の本数(AI。M166 の5本を使った)
    ltouch=2,      # 線に触れた回数(CORE K36。3回以上は「強い」と記録。K23)
    ltol=0.5,      # 同じ高さとみなす幅 線の足の ATR倍(AI)
    lboth=0,       # 触れた回数に、線で下げ止まった谷も数える(AI。初めは山だけ)
    look=100,      # 線の山を探す本数(AI)
    depart=1.0,    # 戻りを数える前に線から離れる幅 線の足の ATR倍(AI)
    back=0.3,      # 終値が線をこれだけ下回ったら線は終わり 線の足の ATR倍(AI)
    wait=48,       # 抜けてから待つ線の足の本数(AI)
    bounce=3,      # 線に触れた足から反発の足までの本数(AI)
    confirm="candle",  # candle(CORE K40・K41) / color(終値が前より上の陽線だけ)
)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


class Ctx:
    """足の組・向き1つぶん。"""

    def __init__(self, mk, htf, ltf, s, p, news=None):
        self.mk, self.s, self.p = mk, s, p
        self.name, self.htf, self.ltf = f"{htf}>{ltf}", htf, ltf
        self.Hb, self.Lb = mk.bars(htf), mk.bars(ltf)
        H, L = self.H, self.L = D.mirror(self.Hb, s), D.mirror(self.Lb, s)
        st, self.flip = mk.state(htf, p["kd"])
        self.st = st * s
        self.ok = self.st == 1  # CORE K08: 上の足の向きだけ
        self.extra = np.zeros(len(self.st), bool)
        if p["m176"] and htf in ("H4", "H1") and ltf == "M15":
            self.extra = D.m176_extra(H, self.st, p["wave"], p["wave_limit"])
            self.ok = self.ok | self.extra
        self.lst = mk.state(ltf, p["kd"])[0] * s
        self.hph, self.hpl = D.pivots(H.h, H.l, p["kd"])
        self.j = np.searchsorted(H.end, L.end, side="right") - 1  # 判断の時までに閉じた上の足
        self.news = news or F.News(mk.pair)
        self.e25 = ema(L.c, 25)
        self.macd = ema(L.c, 12) - ema(L.c, 26)
        self.lows3 = D.pivots(L.h, L.l, p["kp"])[1]
        self.lives, self._lives = [], None  # 上の足の線が生きていた区間(根拠の記録に使う)

    # ------------------------------------------------------------ 行を作る
    def row(self, method, etype, pattern, e, stop_ref, top_i, low_i, level, break_i, more):
        """判断の足 e の終値で入る行。利益が損の2倍かどうかは後で絞る(列に書くだけ)。"""
        L, H, p, s, mk = self.L, self.H, self.p, self.s, self.mk
        a = L.a[e]
        j = int(self.j[e])
        atr_buf = a if p["buf_atr"] == "ltf" else H.a[j]
        entry, stop = L.c[e], stop_ref - p["buf"] * atr_buf  # CORE K53, K55: 型の外
        if not entry > stop:
            return None
        risk = entry - stop
        peak = L.h[top_i]  # 押しが始まった高値(売りは安値)
        # CORE K57: 利確は実際の節目(押しが始まった高値)。近い線と型の高さは別の列
        hh = self.hph[(self.hph + p["kd"] <= j) & (self.hph >= j - p["near"])]
        cand = [x for x in (*H.h[hh], peak) if x > entry]
        near = min(cand) if cand else np.nan  # 近い主要な反対の線(M162 Q7。読みは AI)
        height = more.pop("height", np.nan)
        th = level + height if height == height else np.nan  # スライド8: 型の高さを首から
        rr = lambda x: round(float((x - entry) / risk), 3) if x == x else np.nan
        val = lambda v: round(float(s * v), 5) if v == v else np.nan
        end = self.Lb.end[e]
        when = pd.Timestamp(end)
        pip = D.pip_size(mk.pair)
        spread = mk.spread_at(end) / pip
        r = dict(pair=mk.pair, top_time=str(pd.Timestamp(self.Lb.t[top_i])), ladder=self.name, side="long" if s > 0 else "short", method=method, etype=etype,
                 pattern=pattern, time=str(when), i=int(e), break_i=int(break_i), top_i=int(top_i), low_i=int(low_i),
                 entry=val(entry), stop=val(stop), line=val(level), target=val(peak), target_near=val(near),
                 target_height=val(th), rr_top=rr(peak), rr_near=rr(near), rr_height=rr(th),
                 opp=str(mk.low_minute(self.Lb, low_i, s)),
                 pull_over=int(L.h[top_i + 1:e + 1].max() > peak) if e > top_i else 0,
                 under_m176=int(self.extra[j] and self.st[j] != 1),
                 stop_pips=round(float(risk / pip), 2), spread_pips=round(float(spread), 2),
                 stop_over_spread=round(float(risk / pip / spread), 2) if spread > 0 else np.nan)
        # 入らない決まり(印を付けるだけ。表を作る時に外す)
        fall = lambda n, hn, both=False: int(F.sharp(self.Lb, e, n, s, both=both) or
                                             (hn > 0 and F.sharp(self.Hb, j, hn, s, both=both)))
        r.update(news=int(self.news.near(when)), news30=int(self.news.near(when, 30)),
                 news_day_unknown=int(self.news.untimed_day(when)),
                 fall=fall(F.FALL_BARS, F.FALL_HBARS), fall_entry_only=fall(F.FALL_BARS, 0),
                 fall_n1=fall(1, F.FALL_HBARS), fall_n16=fall(16, F.FALL_HBARS),
                 fall_both_ways=fall(F.FALL_BARS, F.FALL_HBARS, True),
                 band=int(F.in_band(mk.pair, s, s * entry)),
                 statement_not_collected=int(mk.pair.endswith("JPY")))  # CORE K05: 要人発言は集めていない
        r.update(self.records(e, top_i, low_i, peak, level, break_i, height, etype))
        r.update(more)
        r["daily_against"] = int(r["dir_D"] == ("下" if s > 0 else "上"))  # M170: 記録だけ
        return r

    def records(self, e, top_i, low_i, peak, level, break_i, height, etype):
        """記録だけ。どれも入る条件にしない。"""
        L, H, p, mk = self.L, self.H, self.p, self.mk
        a = L.a[e]
        pull = L.l[low_i]
        # CORE K45: 指標は「使わない」(条件にしない)
        # 根拠(スライド18)。定義は AI の仮定
        if self._lives is None:
            self._lives = np.array(self.lives, float).reshape(-1, 3).T
        lv, b0, d0 = self._lives
        line = bool(((b0 <= e) & (e <= d0) & (np.abs(pull - lv) <= 0.5 * a)).any())
        span = slice(max(low_i - 3, 1), e + 1)
        g_ema = bool((L.l[span] <= self.e25[span] + p["touch"] * L.a[span]).any()
                     and L.c[e] > self.e25[e] and self.e25[e] > self.e25[max(e - 5, 0)])
        k = int(np.searchsorted(self.lows3, e - p["kp"], side="right"))
        g_macd = False
        if k >= 2:
            x, y = self.lows3[k - 2], self.lows3[k - 1]
            g_macd = bool(L.l[y] <= L.l[x] and self.macd[y] > self.macd[x] and y >= top_i)
        g_pin = any(F.candle(L, u) == "ピンバー" and L.l[u] <= pull + 0.5 * a for u in range(max(low_i - 1, 1), e + 1))
        g = dict(g_dow=int(self.ok[self.j[e]]), g_line=int(line), g_ema=int(g_ema), g_macd=int(g_macd), g_pin=int(g_pin))
        g["grounds"] = sum(g.values())
        # フィボ(記録だけ)
        own = int(np.searchsorted(H.t, L.t[top_i], side="right") - 1)
        closed = int(self.j[e])                 # 判断の時に閉じている上の足まで。閉じていない分は入る足の、一番高い所まで
        x = int(np.searchsorted(L.t, H.end[closed]))
        tail = L.l[x:top_i + 1].min() if own > closed and x <= top_i else np.inf
        last = min(own, closed)
        big0 = min(H.l[max(0, own - p["wave"] + 1):last + 1].min(), tail)
        before = self.hpl[(self.hpl < own) & (self.hpl <= closed - p["kd"])]   # 確定した谷だけ
        last0 = min(H.l[before[-1]:last + 1].min(), tail) if len(before) else np.nan
        ret = lambda a0: round(float((peak - pull) / (peak - a0)), 3) if a0 == a0 and peak > a0 else np.nan
        g.update(fib_big=ret(big0), fib_last=ret(last0), candle=F.candle(L, e),
                 entry_strategy="breakout" if etype == "break" else "retest",  # CORE K43
                 ltf_dow_same=int(self.lst[e] == 1))
        # 戻りの前に、利確までのうちどれだけ進んでいたか(戻って入る型だけ)
        if etype == "return" and e > break_i:
            far = L.h[break_i:e + 1].max()
            g["gone_to_top"] = round(float((far - level) / (peak - level)), 3) if peak > level else np.nan
            g["gone_to_height"] = round(float((far - level) / height), 3) if height == height and height > 0 else np.nan
            g["retest_depth_atr"] = round(float((L.l[break_i + 1:e + 1].min() - level) / a), 3)
        T = self.Lb.end[e]
        for tf in ("W", "D", "H4", "H1"):  # CORE K07
            b = mk.bars(tf)
            n = int(np.searchsorted(b.end, T, side="right"))
            v = mk.state(tf, p["kd"])[0][n - 1] if n else 0
            g["dir_" + tf] = {1: "上", -1: "下", 0: "不明"}[int(v)]
        return g


class Shapes(Ctx):
    """(1) 反転の型 と (2) 継続の型。"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        L, p = self.L, self.p
        self.ph, self.pl = D.pivots(L.h, L.l, p["kp"])
        self.isph, self.ispl = np.zeros(len(L.c), bool), np.zeros(len(L.c), bool)
        self.isph[self.ph] = True
        self.ispl[self.pl] = True
        self.ha, self.hb = np.searchsorted(L.t, self.H.t), np.searchsorted(L.t, self.H.end)
        self.own = np.searchsorted(self.H.t, L.t, side="right") - 1
        self._tops()

    def _tops(self):
        """下の足 t ごとに、押しが始まる高値の足 top[t] と、その後の一番安い足 low[t]。
        高値 = 上の足で最後に決まった山から後の一番高い所(AI)。"""
        H, L, k = self.H, self.L, self.p["kd"]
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
                    first = int(self.hph[nh - 1])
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
        """抜けの次の足が、向きの色で、抜けた足の終値より先で閉じたか(CORE K28)。"""
        L = self.L
        return t + 1 < len(L.c) and L.c[t + 1] > L.c[t] and L.c[t + 1] > L.o[t + 1]

    def breaks_at(self, t, line):  # CORE K28
        L, m = self.L, self.p["margin"]
        return L.c[t] > line(t) + m * L.a[t] and L.c[t - 1] <= line(t - 1) + m * L.a[t - 1]

    def confirmed(self, R, t):
        """後の底 R が、入る足(抜けの足+1)までに確定した左右 rpiv 本の谷か。doctrine 284〜288行。"""
        L, k = self.L, self.p["rpiv"]
        e = t + (1 if self.p["nextbar"] else 0)
        if not k:
            return True
        if R - k < 0 or R + k > e:
            return False
        return bool((L.l[R] < L.l[R - k:R]).all() and (L.l[R] <= L.l[R + 1:R + k + 1]).all())

    def prior(self, x1, hi, lo):
        """型の最初の点より前: 型の高さ×prior_k だけ下から来たら below、上から来たら above(買いの向き)。"""
        L, k = self.L, self.p["prior_k"]
        a0 = max(0, x1 - 4000)
        d = k * (hi - lo)
        up = np.nonzero(L.h[a0:x1] > hi + d)[0]
        dn = np.nonzero(L.l[a0:x1] < lo - d)[0]
        u, v = (up[-1] if len(up) else -1), (dn[-1] if len(dn) else -1)
        return "below" if v > u else "above" if u > v else "none"

    def broke_before(self, first, t, line):
        L, m = self.L, self.p["margin"]
        u = np.arange(first + 1, t)
        if not len(u) or not self.p["first"]:
            return False
        over = L.c[u] > line(u) + m * L.a[u]
        if self.p["nextbar"]:
            over &= (L.c[u + 1] > L.c[u]) & (L.c[u + 1] > L.o[u + 1])
        return bool(over.any())

    def double_bottoms(self, t, top, low):  # CORE K33, K34
        L, p, kp = self.L, self.p, self.p["kp"]
        ph = self.ph[np.searchsorted(self.ph, top, side="right"):np.searchsorted(self.ph, t - kp, side="right")]
        if not len(ph):
            return None
        m = p["margin"]
        ph = ph[(L.c[t] > L.h[ph] + m * L.a[t]) & (L.c[t - 1] <= L.h[ph] + m * L.a[t - 1])]
        for N in ph[::-1]:
            N = int(N)
            if N + 1 >= t:
                continue
            level = L.h[N]
            R = N + 1 + int(np.argmin(L.l[N + 1:t]))
            if L.l[t] < L.l[R] or not self.confirmed(R, t):
                continue
            line = lambda i, v=level: v + 0 * i
            pl = self.pl[np.searchsorted(self.pl, top, side="right"):np.searchsorted(self.pl, N)]
            for A in pl[::-1]:
                A = int(A)
                if p["neckmax"] and L.h[A + 1:t].max() > level:  # 首は型の中で一番高い所(抜けの足の前まで)
                    break
                if (p["leftlow"] and L.l[A] > L.l[A:N + 1].min()) or abs(L.l[A] - L.l[R]) > p["tol"] * L.a[R]:
                    continue
                bottom = min(L.l[A], L.l[R])
                if p["atlow"] and bottom > L.l[low]:
                    continue
                if self.own[A] - self.own[top] < p["gap"] or t - R > p["ext"] * (R - A):
                    continue
                if self.broke_before(N, t, line):
                    break
                return dict(pattern="DB", line=line, pts=dict(A=A, N=N, R=R), bottom=bottom, stop_ref=bottom,
                            height=level - bottom, width=R - A)
        return None

    def inverse_hs(self, t, top, low):  # CORE K33, K35
        L, p, kp = self.L, self.p, self.p["kp"]
        upto = np.searchsorted(self.ph, t - kp, side="right")
        N2s = self.ph[np.searchsorted(self.ph, top, side="right"):upto][-10:]
        if not len(N2s):
            return None
        lows = self.pl[np.searchsorted(self.pl, top, side="right"):np.searchsorted(self.pl, t - kp, side="right")]
        heads = [low] if p["atlow"] else list(lows[-p["heads"]:])
        for N2 in N2s[::-1]:
            N2 = int(N2)
            if N2 + 1 >= t:
                continue
            R = N2 + 1 + int(np.argmin(L.l[N2 + 1:t]))  # 右肩 = 首2の後の一番安い所
            if L.l[t] < L.l[R] or not self.confirmed(R, t):
                continue
            for Hd in heads:
                Hd = int(Hd)
                if not (Hd < N2 and self.ispl[Hd]) or (p["neckmax"] and L.h[Hd:t].max() > L.h[N2]):
                    continue
                if not L.l[Hd] < L.l[R] - p["head"] * L.a[R] or (p["leftlow"] and L.l[Hd] > L.l[Hd:N2 + 1].min()):
                    continue
                for A in lows[:np.searchsorted(lows, Hd)][::-1][:10]:
                    A = int(A)
                    N1 = A + int(np.argmax(L.h[A:Hd + 1]))
                    if not (A < N1 < Hd) or not self.isph[N1]:
                        continue
                    if p["headmin"] and L.l[Hd] > L.l[N1:N2 + 1].min():
                        continue
                    if (p["leftlow"] and L.l[A] > L.l[A:N1 + 1].min()) or not L.l[Hd] < L.l[A] - p["head"] * L.a[A]:
                        continue
                    if min(L.h[N1], L.h[N2]) <= max(L.l[A], L.l[R]):
                        continue
                    if self.own[A] - self.own[top] < p["gap"] or t - R > p["ext"] * (R - A):
                        continue
                    slope = (L.h[N2] - L.h[N1]) / (N2 - N1)
                    line = lambda i, y=L.h[N1], x=N1, g=slope: y + g * (i - x)
                    if not self.breaks_at(t, line):
                        continue
                    if not (line(A) > L.l[A] and line(R) > L.l[R]) or self.broke_before(N2, t, line):
                        continue
                    return dict(pattern="IHS", line=line, pts=dict(A=A, N=N1, Hd=Hd, N2=N2, R=R), bottom=L.l[Hd],
                                stop_ref=L.l[R], height=line(Hd) - L.l[Hd], width=R - A)
        return None

    def continuation(self, t, top, low):  # CORE K38
        """継続の型(スライド7: 上昇フラッグ・上が平らな三角。売りは鏡)。"""
        L, p, kp = self.L, self.p, self.p["kp"]
        hs = self.ph[np.searchsorted(self.ph, top):np.searchsorted(self.ph, t - kp, side="right")]
        ls = self.pl[np.searchsorted(self.pl, top, side="right"):np.searchsorted(self.pl, t - kp, side="right")]
        hs = np.unique(np.r_[top, hs]) if top < t - kp else hs
        if len(hs) < 2 or len(ls) < 2:
            return None
        x1, x2 = int(hs[-2]), int(hs[-1])
        y2 = int(ls[-1])
        before = ls[ls < x2]
        if not len(before):
            return None
        y1 = int(before[-1])
        if not (x1 < y1 < x2 < y2):
            return None
        tol = p["tol"] * L.a[t]
        up = (L.h[x2] - L.h[x1]) / (x2 - x1)
        dn = (L.l[y2] - L.l[y1]) / (y2 - y1)
        line = lambda i: L.h[x1] + up * (i - x1)
        under = lambda i: L.l[y1] + dn * (i - y1)
        dhi, dlo = L.h[x2] - L.h[x1], L.l[y2] - L.l[y1]
        w0, w1 = line(x1) - under(x1), line(y2) - under(y2)
        if w0 <= 0 or w1 <= 0:
            return None
        if abs(dhi) <= tol and dlo > tol:
            kind = "TRI"
        elif dhi < -tol and dlo < -tol and 0.7 <= w1 / w0 <= 1.3:
            kind = "FLAG"
        else:
            return None
        if t - y2 > p["ext"] * (y2 - x1) or not self.breaks_at(t, line):
            return None
        span = np.arange(x1, t)
        if (L.c[span] > line(span) + p["margin"] * L.a[span]).any() and self.broke_before(x2, t, line):
            return None
        if (L.h[x1:y2 + 1] > line(np.arange(x1, y2 + 1)) + tol).any() or \
           (L.c[y1:t + 1] < under(np.arange(y1, t + 1)) - p["margin"] * L.a[y1:t + 1]).any():
            return None
        floor = min(under(t), L.l[y2:t + 1].min())
        prior = self.prior(x1, max(L.h[x1], L.h[x2]), min(L.l[y1], L.l[y2]))
        return dict(pattern=kind, prior=prior, line=line, pts=dict(A=x1, N=x2, B1=y1, R=y2), bottom=L.l[y1:t + 1].min(),
                    stop_ref=floor, height=None, width=y2 - x1)

    def shape_row(self, method, etype, e, hit, top, low, t_break):
        # CORE K54: 損切りは型の値段(右肩・山谷・三角の下)が元。値幅だけの損切りは使わない
        L, pts = self.L, hit["pts"]
        stop0 = hit["stop_ref"] - self.p["buf"] * L.a[e]
        if (L.l[pts["R"] + 1:e + 1] <= stop0).any():
            return None
        if self.p["lowfix"] and e > top:  # 判断の足で押しの底が動いたら、その底を使う
            low = top + 1 + int(np.argmin(L.l[top + 1:e + 1]))
        if method == "reversal" and self.p["atlow"] and hit["bottom"] > L.l[low]:
            return None
        if method == "cont" and self.p["cont_split"] and hit["prior"] != "below":
            method = "cont_pull"  # 押しの終わりの旗・三角(所有者 M162 Q4)。継続には足さない
        more = dict(height=hit["height"] if hit["height"] is not None else np.nan)
        if hit["pattern"] == "IHS":
            more["shoulder_ratio"] = round((pts["Hd"] - pts["A"]) / (pts["R"] - pts["Hd"]), 3)
        r = self.row(method, etype, hit["pattern"], e, hit["stop_ref"], top, low, hit["line"](t_break), t_break, more)
        if r:
            r["bottom_above_low"] = int(hit["bottom"] > L.l[low])
            r.update(self.shape_records(hit, top, low, t_break))
            for k, v in pts.items():
                r["p_" + k] = int(v)
        return r

    def shape_records(self, hit, top, low, t):
        """形の記録(M170: 記録だけで、落とさない)。"""
        L, pts = self.L, hit["pts"]
        pull = L.h[top] - L.l[low]
        out = dict(prior=hit.get("prior", ""))
        height = hit["height"]
        if height is None:
            height = L.h[pts["A"]:pts["R"] + 1].max() - hit["bottom"]
        out["shape_over_pull"] = round(float(height / pull), 3) if pull > 0 else np.nan
        if hit["pattern"] == "IHS" and height > 0:
            out["break_over_neck2"] = int(L.c[t] > L.h[pts["N2"]])
            out["neck_slope_over_head"] = round(float((L.h[pts["N2"]] - L.h[pts["N"]]) / height), 3)
            out["rs_over_head"] = round(float((hit["line"](pts["R"]) - L.l[pts["R"]]) / height), 3)
        return out

    def run(self, method):
        """抜けで入る行と、後で首の近くに戻って入る行(スライド8の①②)。"""
        L, p = self.L, self.p
        first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
        step = 1 if p["nextbar"] else 0
        rows, breaks = [], []
        finders = (self.inverse_hs, self.double_bottoms) if method == "reversal" else (self.continuation,)
        if method == "reversal" and p["finder"] == "db":
            finders = (self.double_bottoms,)
        for t in range(max(first, 1), len(L.c) - step):
            top, low = int(self.top[t]), int(self.low[t])
            e = t + step
            if top < 0 or low < 0 or not self.ok[self.j[e]] or not L.a[t] > 0:
                continue
            if step and not self.cont(t):
                continue
            for find in finders:
                hit = find(t, top, low)
                if hit:
                    r = self.shape_row(method, "break", e, hit, top, low, t)
                    if r:
                        rows.append(r)
                        breaks.append((t, e, hit, top, low))
                    break  # 同じ足は1件(逆三尊を先に見る)
        return rows + self.returns(method, breaks)

    def returns(self, method, breaks):
        """抜けた後に首から離れ、首の近くへ戻って、向きの色で反発した足の終値。型1つに1回。"""
        L, p = self.L, self.p
        rows = []
        for t, e, hit, top, low in breaks:
            line = hit["line"]
            stop0 = hit["stop_ref"] - p["buf"] * L.a[e]
            left = False
            limit = t + int(max(p["rwait"] * hit["width"], 1))
            for u in range(t + 1, min(limit + 1, len(L.c))):
                lv, a = line(u), L.a[u]
                if L.l[u] <= stop0 or L.c[u] < lv - p["margin"] * a or L.h[u] > L.h[top] or not self.ok[self.j[u]]:
                    break  # 押しの始まりの高値を超えたら、押しは終わり
                if left and L.l[u] <= lv + p["touch"] * a and L.c[u] > lv and L.c[u] > L.o[u] and L.c[u] > L.c[u - 1]:
                    r = self.shape_row(method, "return", u, hit, top, low, t)
                    if r:
                        rows.append(r)
                    break
                if L.l[u] > lv + p["away"] * a:
                    left = True
        return rows


class Lines(Ctx):
    """(3) 抜けた水平線に戻って反発(スライド9)。線の足 = 上の足(主)か入る足(比べる用)。"""

    def __init__(self, mk, htf, ltf, s, p, news=None, frame="htf"):
        super().__init__(mk, htf, ltf, s, p, news)
        self.frame = frame
        self.A = self.H if frame == "htf" else self.L

    def setups(self):  # CORE K23, K36
        """抜けた線の一覧。3回以上止められた山の値段を、終値で抜けて次の足も続いた物。"""
        A, p = self.A, self.p
        k, m, n = p["lk"], p["margin"], len(A.c)
        highs, lows = D.pivots(A.h, A.l, k)
        nxt = np.r_[(A.c[1:] > A.c[:-1]) & (A.c[1:] > A.o[1:]), False] if p["nextbar"] else np.ones(n, bool)

        def crossed(level, a, b):
            """足 a..b-1 に、level を確かに抜けた足があるか。"""
            u = np.arange(max(a, 1), b)
            return bool(len(u)) and bool(((A.c[u] > level + m * A.a[u]) & (A.c[u - 1] <= level + m * A.a[u - 1]) & nxt[u]).any())

        out, alive, known, nh = [], [], [], 0
        for i in range(1, n - 1):
            while nh < len(highs) and highs[nh] + k <= i:
                q = int(highs[nh])
                nh += 1
                known.append(q)
                if not crossed(A.h[q], q + 1, i):
                    alive.append(q)
            # 探す本数より古い山はもう使わないので捨てる(結果は同じ。速くするだけ)
            while known and i - known[0] > p["look"]:
                known.pop(0)
            while alive and i - alive[0] > p["look"]:
                alive.pop(0)
            if not alive or not np.isfinite(A.a[i]):
                continue
            broken = [q for q in alive if A.c[i] > A.h[q] + m * A.a[i] and A.c[i - 1] <= A.h[q] + m * A.a[i - 1]]
            if not broken or not nxt[i]:
                continue
            alive = [q for q in alive if q not in broken]
            best = None
            for q in broken:
                lv = A.h[q]
                touch = [x for x in known if i - x <= p["look"] and lv - p["ltol"] * A.a[i] <= A.h[x] <= lv]
                extra = 0
                if p["lboth"]:
                    near = lows[(lows + k <= i) & (lows >= i - p["look"])]
                    extra = int((np.abs(A.l[near] - lv) <= p["ltol"] * A.a[i]).sum())
                if len(touch) + extra < p["ltouch"] or crossed(lv, min(touch) + 1, i):
                    continue
                if best is None or lv > best["lv"]:
                    a0 = max(0, i - p["look"])
                    side = np.sign(A.c[a0:min(touch)] - lv)
                    pip = D.pip_size(self.mk.pair)
                    step = 100 * pip  # キリ番 = 100pips ごと(AI)
                    best = dict(lv=lv, i=i, a=A.a[i], touches=len(touch) + extra, first=min(touch),
                                prior_breaks=int((np.diff(side[side != 0]) != 0).sum()),
                                round_atr=round(float(abs(lv - np.round(lv / step) * step) / A.a[i]), 2))
            if best:
                out.append(best)
        return out

    def run(self):  # CORE K24
        L, A, p = self.L, self.A, self.p
        H = self.Hb if self.frame == "htf" else self.Lb  # 線の足の時刻
        first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
        rows, self.found = [], []
        for u0 in self.setups():
            i, lv, aH = u0["i"], u0["lv"], u0["a"]
            start = int(np.searchsorted(L.t, H.end[i + 1]))
            end = int(np.searchsorted(L.end, H.end[min(i + 1 + p["wait"], len(H.end) - 1)], side="right"))
            x = int(np.searchsorted(L.t, H.t[i]))
            if start <= x or start >= len(L.c):
                continue
            top_i = x + int(np.argmax(L.h[x:start]))
            departed = bool(A.h[i:i + 2].max() >= lv + p["depart"] * aH)  # 本当に離れてからの戻りだけ数える
            in_ep, touch_no, done, ep_top, ep_top_i, last, death = False, 0, False, 0.0, 0, 0, end
            for u in range(start, min(end, len(L.c))):
                a = L.a[u]
                if L.c[u] < lv - p["back"] * aH:
                    death = u
                    break
                if not in_ep:
                    if L.h[u] > L.h[top_i]:
                        top_i = u
                    if departed and L.l[u] <= lv + p["touch"] * a:
                        in_ep, done, last, ep_top_i, ep_top = True, False, u, top_i, L.h[top_i]
                        touch_no += 1
                    elif L.h[u] >= lv + p["depart"] * aH:
                        departed = True
                if not in_ep:
                    continue
                if L.l[u] <= lv + p["touch"] * a:
                    last = u
                if L.h[u] > ep_top:  # 押しの始まりの高値を超えた: この押しは終わり
                    in_ep, departed, top_i = False, True, u
                    continue
                if not done and touch_no <= 2 and u - last <= p["bounce"] and L.c[u] > lv and self.ok[self.j[u]] \
                        and u >= first and u > ep_top_i:
                    kind = F.candle(L, u) if p["confirm"] == "candle" else \
                        ("陽線" if L.c[u] > L.o[u] and L.c[u] > L.c[u - 1] else "")  # CORE K40
                    if kind:
                        low = ep_top_i + 1 + int(np.argmin(L.l[ep_top_i + 1:u + 1]))
                        more = dict(touches=u0["touches"], prior_breaks=u0["prior_breaks"], round_atr=u0["round_atr"],
                                    line_break=str(pd.Timestamp(H.end[i])), line_first=str(pd.Timestamp(H.t[u0["first"]])),
                                    height=np.nan)
                        more["strong_line"] = int(u0["touches"] >= 3)  # CORE K23
                        r = self.row(f"line_{self.frame}", f"touch{touch_no}", "LINE", u, min(L.l[low], lv), ep_top_i, low,
                                     lv, start, more)
                        if r:
                            rows.append(r)
                            done = True
                if L.h[u] >= lv + p["depart"] * aH and u != last:
                    in_ep, departed = False, True
            self.found.append((lv, start, death))
        return rows


METHODS = ("reversal", "cont", "line_htf", "line_ltf")  # 探し方。cont の行のうち前が逆の動きの物は method="cont_pull"


def find(mk, htf, ltf, params=None, methods=METHODS):
    """1つの足の組の入りの表。同じ方法・向き・入り方で同じ時刻は1件。"""
    # CORE K44: 指標は入る・入らない・向きのどれも決めない(records の列だけ)
    # CORE K52: 入る値段・損切り・利確は判断の足の行に書き、後で動かさない
    p = dict(P, **(params or {}))
    news = F.News(mk.pair)
    rows = []
    for s in (1, -1):
        hl = Lines(mk, htf, ltf, s, p, news, "htf")
        lr = hl.run()
        if "line_htf" in methods:
            rows += lr
        if "line_ltf" in methods:
            ll = Lines(mk, htf, ltf, s, p, news, "ltf")
            ll.lives = hl.found
            rows += ll.run()
        if {"reversal", "cont"} & set(methods):
            sh = Shapes(mk, htf, ltf, s, p, news)
            sh.lives = hl.found
            for m in ("reversal", "cont"):
                if m in methods:
                    rows += sh.run(m)
    d = pd.DataFrame(rows)
    if len(d):
        d = d.sort_values(["time", "ladder", "method", "etype"], kind="stable") \
             .drop_duplicates(["ladder", "method", "side", "etype", "time"]).reset_index(drop=True)
    return d
