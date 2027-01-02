"""round40: 入り方ごとの候補と、資料の決まりで残した入り。成績と、判断より後の値動きは計算しない。
どの値も判断の5分足が閉じた時までの足で決まる。買いの向きで書き、売りは値段の符号を反対にした足に同じ決まりを当てる。

T0 今の作り(big_wave/code のまま)       T1 形+転換の線(戻り帯は要らない)
T2 最後の上げの戻り帯+形                T3 大きい波の戻り帯+転換の線(形なし)
T4 最後の上げの戻り帯+転換の線(形なし)   T5 4時間足の横の線×15分足の斜めの線(所有者が「合っている」とした図)
T6 横の線の手前でためてから抜け(資料の例8)
python gen40.py PAIR  -> scratch に入りの表"""
import sys

import lib40 as B
from lib40 import F, L, Rc, Q, np, pd
import candles as C
import targets as G
from common import pivot_flags

NAMES = {"T0": "今の作り(波全体の帯+形)", "T1": "形+昔の線(帯なし)", "T2": "最後の波の帯+形",
         "T3": "波全体の帯+昔の線(形なし)", "T4": "最後の波の帯+昔の線(形なし)",
         "T5": "横の線×斜めの線", "T6": "横の線の手前でためて抜け"}
PRIME = Rc.ZONE_AXIS                                     # 50〜61.8%
WAIT, TOL5 = F.WAIT, Rc.OVERLAP                          # 24本まで / 5分足の ATR×0.5
ADR_N = 14


class Leg(F._Side):
    """最後の上げ(A の波。所有者 M168「別に記録」): 4時間足が上向きの間の、最後の確定した谷から、直近の一番高い所まで。"""

    def __init__(self, P, bars, ctx, ix, sign):
        super().__init__(P, bars, ctx, ix, sign)
        lo = pivot_flags(self.H4h, self.H4l, P.k_h4)[1]
        self.plow, self.k = np.nonzero(lo)[0], P.k_h4
        self.memo = {}

    def foot(self, e4, j):
        if (e4, j >= e4) not in self.memo:
            p = self.plow[:np.searchsorted(self.plow, min(e4, j) - self.k)]
            self.memo[(e4, j >= e4)] = int(p[-1]) + int(np.argmin(self.H4l[p[-1]:min(e4, j) + 1])) if len(p) else -1
        return self.memo[(e4, j >= e4)]

    def wave(self, t):
        j, jd = self.ix["H4"][t], self.ix["D"][t]
        if j < 0 or jd < 0 or not np.isfinite(self.a[t]) or self.state[j] != "up":
            return None
        e4 = int(self.ix["ext"][j])
        end, e5 = self.H4h[e4], int(self.hi_bar[e4])
        s = self.last[j] + 1
        if s <= t:
            q = s + int(np.argmax(self.h[s:t + 1]))
            if self.h[q] > end:
                e4, end, e5 = int(j) + 1, self.h[q], q
        i0 = self.foot(e4, int(j))
        if i0 < 0 or end <= self.H4l[i0] or e5 >= t:
            return None
        return F.SimpleNamespace(i0=i0, e4=e4, e5=e5, start=self.H4l[i0], end=end, j=int(j), jd=int(jd))


def with_side(cls, fn, *a):
    keep, F._Side = F._Side, cls
    try:
        return fn(*a)
    finally:
        F._Side = keep


class Kit:
    """1つの通貨の部品。"""

    def __init__(self, pair, end=None):
        self.pair, self.tally = pair, {}
        self.ok = lambda z: z["good"]                       # 使う線。上限を数える時だけ「どんな線でも」に替える
        self.P, self.bars, self.ctx = B.base(pair, end)
        self.ix = F.build_index(self.bars, self.ctx[1])
        a = (self.P, self.bars, self.ctx)
        store = B.SCR / f"rows_{pair}.pkl"                  # 期間の全部の時だけ、行を置いておく
        if end is None and store.exists():
            self.big_rows, self.leg_rows = pd.read_pickle(store)
        else:
            self.big_rows = pd.concat([F.pattern_rows(*a), F.shape_rows(*a)], ignore_index=True)
            self.leg_rows = pd.concat([with_side(Leg, F.pattern_rows, *a), with_side(Leg, F.shape_rows, *a)], ignore_index=True)
            if end is None:
                pd.to_pickle((self.big_rows, self.leg_rows), store)
        self.J = Q.Judge(self.P, self.bars, self.big_rows)
        self.book = self.J.book
        self.big = {s: F._Side(*a, self.ix, s) for s in (1, -1)}
        self.leg = {s: Leg(*a, self.ix, s) for s in (1, -1)}
        self.memo, self.flag = {}, {}
        for s in (1, -1):
            self.flag[s] = flags(self.book.side[s]["E"])
        self.ends = self.bars["E"].end.values

    def hlines(self, sign, n):
        """n 本の4時間足が閉じた時の、2回以上抑えられた横の線(lines.flip_lines と同じ①②③の測り方)。
        m = 強く突破した足(まだなら -1)、r = 突破の後に床として止まった足(まだなら -1)。後で帯の下に閉じた線は捨てる。
        人が使う線か(資料の4つのふるい): 4時間足で引ける・タッチ3点以上・ブレイク3回未満。キリ番は記録。"""
        if (sign, n) in self.memo:
            return self.memo[(sign, n)]
        s0 = max(0, n - L.PERIOD - 10)
        full = self.book.side[sign]["H4"]
        d = full.iloc[s0:n]
        out = []
        if n > 30:
            l, h, c, atr = d.l.values, d.h.values, d.c.values, d.atr.values
            hs = L.swings(d)[0]
            hs = hs[hs >= max(0, len(d) - L.PERIOD)]
            for x, a in enumerate(hs):
                for b in hs[x + 1:]:
                    if not abs(h[a] - h[b]) <= L.SAME * atr[min(b + L.K, len(d) - 1)]:
                        continue
                    lo, hi = min(h[a], h[b]), max(h[a], h[b])
                    if (c[a:b + 1] > hi).any():
                        continue
                    broke = np.nonzero(c[b + 1:] >= hi + L.FLIP_BREAK * atr[b + 1:])[0]
                    m = r = -1
                    if len(broke):
                        m = b + 1 + int(broke[0])
                        if (c[m + 1:] < lo).any():
                            continue
                        q = np.nonzero((l[m + 1:] <= hi + L.SAME * atr[m + 1:]) & (l[m + 1:] >= lo - L.SAME * atr[m + 1:]) & (c[m + 1:] > hi))[0]
                        r = m + 1 + int(q[0]) if len(q) else -1
                    f = L.four_filters(d, [], (lo + hi) / 2)
                    out.append(dict(lo=float(lo), hi=float(hi), a=int(a + s0), b=int(b + s0), m=int(m + s0) if m >= 0 else -1,
                                    r=int(r + s0) if r >= 0 else -1, capped=bool(not (c[b + 1:] > hi).any()),
                                    touches=f["touches"], breaks=f["breaks"], round=f["round"], good=bool(f["strong"] and not f["worn"])))
        self.memo[(sign, n)] = out
        return out


def flags(d):
    """candles.kinds の反転の足(ピンバー・包み足・ATR×2以上の足)と、candles.confirm_candle を全部の足で。"""
    o, h, l, c, a = (d[k].values for k in ("o", "h", "l", "c", "atr"))
    po, pc = np.r_[np.nan, o[:-1]], np.r_[np.nan, c[:-1]]
    body, up, down = abs(c - o), h - np.maximum(o, c), np.minimum(o, c) - l
    pin = (down >= C.PIN * body) & (down > up)
    eng = (c > o) & (pc < po) & (np.minimum(o, c) <= np.minimum(po, pc)) & (np.maximum(o, c) >= np.maximum(po, pc)) & (body > abs(pc - po))
    big = (body >= C.BIG * a) & (c > o)
    conf = (c - o >= C.CONFIRM * a) & ~(up > C.AGAINST * body)
    return dict(pin=pin, engulf=eng, big_up=big, rev=pin | eng | big, conf=conf)


def base_row(K, X, w, t, kind, low_i, low, neck, stop, **kw):
    """記録に渡す行(実際の値段)。"""
    L5 = w.e5 + 1 + int(np.argmin(X.l[w.e5 + 1:t + 1]))
    return dict(dict(kind=kind, side=X.side, i=t, time=str(pd.Timestamp(K.ends[t])), end_i=w.e5, low_i=low_i, low2_i=low_i, neck_i=low_i, brk_i=t,
                     test1_i=low_i, right_i=low_i, anchor_i=low_i, form="", retrace=round(float((w.end - X.l[L5]) / (w.end - w.start)), 4),
                     daily_bad=bool(X.daily[w.jd] == "down"), same_bar=bool(w.i0 >= w.e4), wave_start_h4=w.i0, wave_end_h4=w.e4,
                     wave_start=X.rv(w.start), wave_end=X.rv(w.end), low=X.rv(low), neck=X.rv(neck), entry=X.rv(X.c[t]),
                     stop=X.rv(stop), stop3=X.rv(stop), g1=X.rv(w.end), g2=X.rv(w.end), returns=0), **kw)


def line_cols(X, z):
    return dict(z_lo=X.rv(z["lo"]), z_hi=X.rv(z["hi"]), z_a=z["a"], z_b=z["b"], z_m=z["m"], z_touches=z["touches"], z_breaks=z["breaks"], z_round=z["round"])


def confirm(X, f, u, first, floor):
    """反転の足 u の後(first 以後)、WAIT 本までの最初の確認の足。床を終値で ATR×0.3 割ったら終わり。"""
    for t in range(u, min(u + WAIT, len(X.c) - 1) + 1):
        if X.c[t] < floor - F.BRK * X.a[t]:
            return None
        if t >= first and f["conf"][t]:
            return t
    return None


def zone_line(K, use):
    """T3(波全体)・T4(最後の上げ): 50〜61.8% の帯と昔の線が重なる所で、反転の足 → 確認の足。"""
    for sign in (1, -1):
        X, f = (K.big if use == "T3" else K.leg)[sign], K.flag[sign]
        for u in np.nonzero(f["rev"])[0]:
            w = X.wave(u)
            if w is None or X.daily[w.jd] == "down" or w.i0 >= w.e4:
                continue
            size = w.end - w.start
            z50, z62, z79 = w.end - PRIME[0] * size, w.end - PRIME[1] * size, w.end - K.P.fib_end * size
            tol = TOL5 * X.a[u]
            if not z62 - tol <= X.l[u] <= z50 + tol:
                continue
            if (X.H4c[w.e4 + 1:w.j + 1] < z79).any():
                continue
            for z in K.hlines(sign, w.j + 1):
                if z["m"] < 0 or not K.ok(z) or not (z["lo"] <= z50 + tol and z["hi"] >= z62 - tol):
                    continue
                if not z["lo"] - tol <= X.l[u] <= z["hi"] + tol:
                    continue
                t = confirm(X, f, u, u, max(z62, z["lo"]))
                if t is None or X.c[t] <= z["lo"]:
                    continue
                w2 = X.wave(t)
                if w2 is None or (w2.i0, w2.e5) != (w.i0, w.e5):
                    continue
                low_i = w.e5 + 1 + int(np.argmin(X.l[w.e5 + 1:t + 1]))
                stop = min(z79, z["lo"], X.l[low_i]) - F.STOP * X.a[t]     # 78.6% と横の線の両方の外
                yield base_row(K, X, w2, t, "C", low_i, X.l[low_i], z["hi"], stop, rev_i=int(u), axes="A+C", **line_cols(X, z))


def slanted15(d, k):
    """15分足の斜めの線(所有者 M039): 始点=期間の一番安い足、終点=今の足(20本以上離れる)、両端のほかに2回以上タッチ、一番急な1本。
    間で終値が線を ATR×0.3 以上割った線は使わない。"""
    h, l, c, a = d
    s0 = max(0, k - L.PERIOD + 1)
    p0 = s0 + int(np.argmin(l[s0:k + 1]))
    if k - p0 < L.APART:
        return None
    lo = pivot_flags(h[s0:k + 1], l[s0:k + 1], L.K)[1]
    piv = s0 + np.nonzero(lo)[0]
    piv = piv[piv > p0]
    best = None
    tol = L.TOL * a[k]
    xs = np.arange(p0, k + 1)
    for b in piv:
        m = (l[b] - l[p0]) / (b - p0)
        if m <= 0 or abs(l[k] - (l[p0] + m * (k - p0))) > tol:
            continue
        t = piv[np.abs(l[piv] - (l[p0] + m * (piv - p0))) <= tol]
        if len(t) < L.TOUCHES or (c[xs] < l[p0] + m * (xs - p0) - F.BRK * a[xs]).any():
            continue
        if best is None or m > best["m"]:
            best = dict(m=m, p0=p0, b=int(b), touches=[int(x) for x in t], y=float(l[p0] + m * (k - p0)))
    return best


def cross(K):
    """T5: 4時間足が上向き。昔の天井(横の線)を強く抜けた後、戻って、15分足の上向きの斜めの線と同時に触れた所。反転の足 → 確認の足。"""
    m15 = K.bars["M15"]
    te = K.bars["E"].t.values
    first_e = np.searchsorted(te, m15.t.values)
    last_e = np.searchsorted(K.ends, m15.end.values, side="right") - 1
    for sign in (1, -1):
        X, f = K.leg[sign], K.flag[sign]
        d = m15 if sign > 0 else F.mirror(m15)
        arr = tuple(d[x].values for x in ("h", "l", "c", "atr"))
        a4 = K.book.side[sign]["H4"].atr.values
        for k in range(300, len(d)):
            t0 = int(last_e[k])
            w = X.wave(t0)
            if w is None or X.daily[w.jd] == "down":
                continue
            low, tolh = arr[1][k], L.SAME * a4[w.j]
            zs = [z for z in K.hlines(sign, w.j + 1) if z["m"] >= 0 and K.ok(z) and z["lo"] - tolh <= low <= z["hi"] + tolh and w.e4 >= z["m"]]
            if not zs:
                continue
            K.tally.setdefault("T5 昔の天井まで戻った押し", set()).add((sign, w.e5))
            sl = slanted15(arr, k)
            if sl is None:
                continue
            K.tally.setdefault("T5 ＋15分足の斜めの線にも同時に触れた押し", set()).add((sign, w.e5))
            for z in zs:
                floor = min(z["lo"], sl["y"])
                revs = [u for u in range(int(first_e[k]), min(t0 + WAIT, len(X.c) - 1) + 1)
                        if f["rev"][u] and X.l[u] <= max(z["hi"] + tolh, sl["y"] + L.TOL * arr[3][k])]
                if not revs:
                    continue
                t = confirm(X, f, revs[0], t0, floor)
                if t is None or X.c[t] <= z["hi"]:
                    continue
                w2 = X.wave(t)
                if w2 is None or (w2.i0, w2.e5) != (w.i0, w.e5):
                    continue
                low_i = int(first_e[k]) + int(np.argmin(X.l[first_e[k]:t + 1]))
                stop = min(floor, X.l[low_i]) - F.STOP * X.a[t]
                yield base_row(K, X, w2, t, "X", low_i, X.l[low_i], z["hi"], stop, rev_i=int(revs[0]), axes="C",
                               sl_k=k, sl_p0=sl["p0"], sl_b=sl["b"], sl_y0=X.rv(arr[1][sl["p0"]]), sl_y1=X.rv(sl["y"]),
                               sl_t=";".join(map(str, sl["touches"])), **line_cols(X, z))


PUSH = 24                                                 # 資料の例8「直近2時間」= 5分足24本
PUSHES = L.STRONG_TOUCH                                   # 3回以上(資料「3点以上=強」)。例8は5回。5回以上だけの数も出す


def buildup(K):
    """T6(資料の例8): 4時間足が上向き。まだ抜けていない4時間足の横の線に、直近2時間で3回以上おさえられ、安値が切り上がり、
    終値で抜け、次の足も続いた所。損切り=ためた所の一番安い所(ビルドアップ下限)の外。"""
    for sign in (1, -1):
        X = K.leg[sign]
        h, l, c, a, o = X.h, X.l, X.c, X.a, X.o
        hi, lo = (np.nonzero(q)[0] for q in pivot_flags(h, l, Rc.BUILD_K))
        a4 = K.book.side[sign]["H4"].atr.values
        for t in range(300, len(c) - 1):
            j = int(X.ix["H4"][t])
            if X.state[j] != "up" or X.daily[X.ix["D"][t]] == "down" or not c[t] > o[t] or X.ix["H4"][t + 1] < 0:
                continue
            p = hi[np.searchsorted(hi, t - PUSH):np.searchsorted(hi, t - Rc.BUILD_K)]
            q = lo[np.searchsorted(lo, t - PUSH):np.searchsorted(lo, t - Rc.BUILD_K)]
            for z in K.hlines(sign, j + 1):
                need = z["hi"] + F.BRK * a[t]
                if not (z["capped"] and K.ok(z) and c[t] >= need) or (c[t - PUSH:t] >= z["hi"] + F.BRK * a[t - PUSH:t]).any():
                    continue
                s4 = X.last[j] + 1
                push = [int(i) for i in p if z["lo"] - L.SAME * a4[j] <= h[i]]
                K.tally.setdefault("T6 線を終値で抜けた所", set()).add((sign, z["b"]))
                if len(push) < PUSHES:
                    continue
                K.tally.setdefault("T6 ＋2時間に3回以上おさえられた", set()).add((sign, z["b"]))
                if len(q) < 2 or not l[q[-1]] > l[q[0]] or not l[q[-1]] > l[q[-2]]:
                    continue
                K.tally.setdefault("T6 ＋安値が切り上がる", set()).add((sign, z["b"]))
                n = t + 1
                if not (c[n] > c[t] and c[n] > o[n]):                          # CORE K28: 次の足も続く
                    continue
                foot = X.plow[X.plow <= j - X.k]
                w = F.SimpleNamespace(i0=int(foot[-1]), e4=j, e5=n - 1, start=X.H4l[foot[-1]], end=max(h[n - PUSH:n + 1].max(), c[n]), j=j, jd=int(X.ix["D"][n]))
                low_i = t - PUSH + int(np.argmin(l[t - PUSH:n + 1]))
                if w.end <= w.start or low_i >= n - 1:
                    continue
                r = base_row(K, X, w, n, "U", low_i, l[low_i], z["hi"], l[low_i] - F.STOP * a[n], axes="B", push=";".join(map(str, push)), push_n=len(push),
                             rise=";".join(map(str, map(int, q))), **line_cols(X, z))
                yield dict(r, retrace=0.0, end_i=z["b"], brk_i=t, height=float(z["hi"] - l[low_i]))


def nearest_line(K, sign, T, entry):
    """T6 の利確: すぐ先の主な線(4時間足・日足・週足の、まだ越えられていない確定した山)。無ければ None。"""
    best = None
    for tf in ("H4", "D", "W"):
        d = K.book.view(sign, tf, T)
        h = d.h.values
        k = L.K if tf == "H4" else K.P.k_htf
        ids = np.nonzero(pivot_flags(h, d.l.values, k)[0])[0]
        for i in ids:
            if h[i] > entry and h[i] >= h[i:].max() and (best is None or h[i] < best):
                best = float(h[i])
    return best


def fill(K, d):
    """2つの利確の線・日の値幅・波の速さ(どれも判断より前の足だけ)。
    far = 波全体の端(大きい波が続いている時。無ければその入りの波の端)、near = 今の値段をはさむ直近の4時間足の波の端(所有者 Q7 の絵)。どちらを使うかは AI の仮定。"""
    rows = []
    for r in d.itertuples():
        s = 1 if r.side == "long" else -1
        T = np.datetime64(pd.Timestamp(r.time))
        if r.type == "T6":
            near = nearest_line(K, s, T, s * r.entry)
            far = s * r.neck + r.height
            near = far if near is None else near
            near, far = s * near, s * far
        else:
            w = K.big[s].wave(int(r.i))
            far = r.wave_end if w is None or w.end < s * r.wave_end else s * w.end
            i = G.figure_wave(K.book, r)
            near = r.wave_end if i is None else s * K.book.side[s]["H4"].h.values[i]
        day = K.book.view(s, "D", T).iloc[-ADR_N:]
        adr = float((day.h - day.l).mean())
        bars = max(1, int(r.wave_end_h4) - int(r.wave_start_h4))
        pace = abs(r.wave_end - r.wave_start) / (bars / 6)                  # 1日=4時間足6本
        risk = abs(r.entry - r.stop3)
        out = dict(adr=adr * 100, wave_days=bars / 6, pace=pace * 100)
        for name, g in (("far", far), ("near", near)):
            dist = s * (g - r.entry)
            out.update({f"g_{name}": round(float(g), 3), f"rr_{name}": dist / risk, f"dist_{name}": dist * 100, f"adr_{name}": dist / adr, f"days_{name}": dist / pace})
        rows.append(out)
    return pd.concat([d.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


OWN = {"K30", "K40", "K27"}                              # 入り方ごとに読む決まり(下の judge)


def judge(K, r, kind, count):
    """資料の決まり(round33/summary.md の読み)。round38 と同じ関数を使う。通れば記録を返す。count に落ちた決まりを数える。"""
    def no(k):
        count[k] = count.get(k, 0) + 1
    x = K.J.record(r)
    s = 1 if r.side == "long" else -1
    if kind in ("T1", "T2"):
        good = {(round(z["lo"], 5), round(z["hi"], 5)) for z in K.hlines(s, K.book.closed("H4", np.datetime64(pd.Timestamp(r.time)))) if K.ok(z) and z["r"] >= 0}
        x = dict(x, flips=[z for z in x["flips"] if (round(z["lo"], 5), round(z["hi"], 5)) in good])      # 人が使う線(3点以上・3回未満)だけ
        x["axis_c"] = bool(x["flips"])
        x["line_below"] = bool(x["line_below"])
    if kind == "T1":
        if not x["axis_c"]:
            return no("K36 昔の線(3点以上)が形の所に無い")
        m5, a = K.book.view(s, "E", np.datetime64(pd.Timestamp(r.time))), float(K.bars["E"].atr.iat[int(r.i)])
        points = [int(p) for p in (r.test1_i, r.low_i, r.low2_i) if p >= 0]
        x["reversal"] = next((q for z in x["flips"] for q in [C.reversal_in_zone(m5, points, z["lo"] - TOL5 * a, z["hi"] + TOL5 * a)] if q), None)
        x["eight"], x["five"], x["six"] = Rc.eight_items(x), Rc.five_axes(x), None
        x["six"] = Rc.six_questions(x)
    if kind in ("T3", "T4", "T5"):
        x = dict(x, reversal=(int(r.rev_i), "反転の足"), axis_c=True, line_below=True, drawable=True)
        x["eight"] = Rc.eight_items(x)
        x["six"] = Rc.six_questions(x)
    if kind == "T6":
        f = K.flag[s]["conf"]                              # 抜けた足か次の足が、確認の足(実体 ATR×1.0 以上)なら「はっきりした値動き」
        x = dict(x, drawable=True, confirm=bool(f[int(r.brk_i)] or f[int(r.i)]))
        x["eight"] = Rc.eight_items(x)
        x["six"], x["five"] = Rc.six_questions(x), Rc.five_axes(x)
    for k, rule in Q.RULES.items():
        if k in OWN:
            continue
        if not rule(r, x, True):
            return no(k)
    if kind in ("T1", "T2"):
        if x["reversal"] is None:
            return no("K40")
        if r.kind not in Rc.RETURNS and not x["buildup"]:
            return no("K27")
        axes = int(r.retrace >= Q.AXIS_A_FROM and r.retrace <= F.ZONE[1]) + 1 + int(x["axis_c"])
        if axes < Q.AXES_MIN:
            return no("K30")
    if kind != "T3" and x["favour"]["H4"] != 1:
        return no("K08")
    return x


def patterns(K, kind, count):
    """T1・T2: 最後の上げの後の押しでできた形(finder の形の決まりのまま)。"""
    d = K.leg_rows
    back = d.kind.isin(Rc.RETURNS)
    d = pd.concat([d[back], Q.next_bar(K.book, d[~back].reset_index(drop=True))], ignore_index=True)
    d = d.astype({k: int for k in ("i", "brk_i", "end_i", "low_i", "wave_end_h4", "wave_start_h4")})
    d = d[~d.daily_bad.astype(bool) & ~d.same_bar.astype(bool)]
    if kind == "T2":
        d = d[(d.retrace >= F.ZONE[0]) & (d.retrace <= F.ZONE[1])]
        keep = []
        for r in d.itertuples():                           # 78.6% を4時間足の終値で超えた波は終わり(T0 と同じ)
            X = K.leg[1 if r.side == "long" else -1]
            s = X.sign
            w = X.wave(int(r.i))
            keep.append(w is not None and not (X.H4c[w.e4 + 1:w.j + 1] < w.end - K.P.fib_end * (w.end - w.start)).any())
        d = d[np.array(keep, bool)]
    d = Q.line_stop(K.book, d)
    d = d[[not Q.dead(K.book, r) for r in d.itertuples()]]
    count["形ができた(次の足も続く・日足が逆でない)"] = len(d)
    count["その押しの数"] = len(d.drop_duplicates(["side", "end_i"]))
    return d.sort_values(["i", "side"])


def neck_id(r):
    return int(r.brk_i)


def one_per_pullback(d):
    """1つの押しで、最初に入れた形だけ。抜け1回と、同じネックへの戻り1回まで(所有者 Q5・資料「戻り回数は1〜2回」)。"""
    out = []
    for _, g in d.groupby(["side", "end_i"], sort=False):
        g = g.sort_values("i")
        g = g[g.brk_i == g.brk_i.iloc[0]]
        back = g.kind.isin(Rc.RETURNS)
        out += [g[~back].iloc[:1], g[back].iloc[:1]]
    return pd.concat(out).sort_values(["i", "side"]) if out else d


POOR = lambda d: d[(d.kind != "T") & (d["shape"].fillna("") != "tri_sym")]       # 形の線への戻りと、両側がせばまる三角は別の行


def build(K, kinds=tuple(NAMES)):
    """残った入り(利確が2倍以上かは2つの線で別々に見るので、ここでは落とさない)。"""
    counts, frames = {}, []
    for kind in kinds:
        n = counts[kind] = {}
        if kind == "T0":
            for tgt in ("wave", "figwave"):
                d = K.J.choose(target=tgt)
                if len(d):
                    frames.append(d.assign(type="T0", tgt="far" if tgt == "wave" else "near", part="main"))
            continue
        if kind in ("T1", "T2"):
            d = patterns(K, kind, n)
            src = d.itertuples()
        else:
            gen = {"T3": lambda: zone_line(K, "T3"), "T4": lambda: zone_line(K, "T4"), "T5": lambda: cross(K), "T6": lambda: buildup(K)}[kind]()
            d = pd.DataFrame(list(gen))
            n["候補"] = len(d)
            if len(d):
                n["その押しの数"] = len(d.drop_duplicates(["side", "end_i"]))
                d = d.sort_values(["i", "side"])
            src = d.itertuples()
        ok, seen = [], {}
        for r in src:
            key = (r.side, int(r.end_i))
            if kind not in ("T1", "T2") and key in seen:
                continue
            x = judge(K, r, kind, n)
            if x:
                seen[key] = True
                ok.append(dict(r._asdict(), five=x["five"], flip_n=len(x["flips"]), big_ret=np.nan, h4=x["dirs"]["H4"], day=x["dirs"]["D"], week=x["dirs"]["W"],
                               **(line_cols(K.leg[1 if r.side == "long" else -1], line_of(K, r, x)) if kind in ("T1", "T2") and x["flips"] else {})))
        d = pd.DataFrame(ok)
        n["決まりを全部通った"] = len(d)
        if not len(d):
            continue
        d = d.drop(columns=["Index"]).assign(type=kind)
        if "shape" not in d:
            d["shape"] = ""
        for part, g in (("main", POOR(d)), ("all", d)):
            g = one_per_pullback(g)
            if len(g):
                frames.append(fill(K, g).assign(part=part, tgt=""))
    return counts, frames


def line_of(K, r, x):
    s = 1 if r.side == "long" else -1
    want = {(round(z["lo"], 5), round(z["hi"], 5)) for z in x["flips"]}
    zs = [z for z in K.hlines(s, K.book.closed("H4", np.datetime64(pd.Timestamp(r.time)))) if (round(z["lo"], 5), round(z["hi"], 5)) in want]
    return max(zs, key=lambda z: (z["touches"], z["m"]))


def table(K):
    """round38 の44回も同じ列にそろえた、全部の入り。target: far / near のそれぞれで2倍以上の物。"""
    counts, frames = build(K)
    counts["線"] = {k: v if isinstance(v, int) else len(v) for k, v in K.tally.items()}
    out = []
    for g in frames:
        if (g.type == "T0").all():
            tgt = g.tgt.iloc[0]
            g = fill(K, g.assign(brk_i=g.brk_i.astype(int)))
            for part, q in (("main", POOR(g)), ("all", g), ("built", g)):
                q = q if part == "built" else one_per_pullback(q)
                out.append(q.assign(part=part, target=tgt))
        else:
            for tgt in ("far", "near"):
                q = g[g[f"rr_{tgt}"] >= Rc.RR_MIN]
                out.append(q.assign(target=tgt))
    d = pd.concat(out, ignore_index=True)
    d["stop_pips"] = ((d.entry - d.stop3).abs() * 100).round(1)
    # 根拠の数(資料の3つ): 帯(その入りの波か波全体で50%以上)・形・昔の線
    big = []
    for r in d.itertuples():
        w = K.big[1 if r.side == "long" else -1].wave(int(r.i))
        X = K.big[1 if r.side == "long" else -1]
        big.append(np.nan if w is None else round(float((w.end - X.l[w.e5 + 1:int(r.i) + 1].min()) / (w.end - w.start)), 4))
    d["big_ret"] = big
    in_a = ((d.retrace >= .5) & (d.retrace <= F.ZONE[1]) & (d.type != "T6")) | ((d.big_ret >= .5) & (d.big_ret <= F.ZONE[1]))
    d["axis_a"], d["axis_b"], d["axis_c"] = in_a, d.type.isin(["T0", "T1", "T2", "T6"]), d.type.isin(["T1", "T3", "T4", "T5"]) | (d.get("flip_n", 0) > 0)
    t0 = d.type == "T0"
    d["axis_c"] = np.where(t0, d.flip_retrace.fillna("") != "", d.axis_c.astype(bool))
    d["axis_n"] = d.axis_a.astype(int) + d.axis_b.astype(int) + d.axis_c.astype(int)
    return counts, d


if __name__ == "__main__":
    import json
    import time
    pair = sys.argv[1]
    t0 = time.time()
    K = Kit(pair)
    print(pair, "kit", round(time.time() - t0), flush=True)
    counts, d = table(K)
    d["spread"] = B.spread_at(pair, d.time)
    d.to_pickle(B.SCR / f"table_{pair}.pkl")
    json.dump(counts, open(B.SCR / f"counts_{pair}.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(counts, ensure_ascii=False, indent=0))
    print(d.groupby(["type", "target", "part"]).size().to_string())
    print(pair, "done", round(time.time() - t0))
