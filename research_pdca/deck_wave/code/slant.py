"""slant_ret: 抜けた斜めの線に、少し戻って触れ、すぐ抜けた向きへ進む所で入る(所有者 M211。スライド9・CORE K36 の斜め版)。
別の方法。元の一覧と scan.py の数は変えない。勝ち負けも、判断の足より後も計算しない。

線は src/fx_monitor/live/structure_detector.py:detect_extreme_anchored_trendline を、ground.py の
所有者が受け取った数字(OWNER_LINE・TOP_K・TOL_MULT)でそのまま呼ぶ。線は抜けの足の1本前までの足だけで作り、固定する。
読みは2つ: asis = 関数のまま / strict = 線を越えた山谷は数えない(check/ground2)。期間 60・120・250 本。
値段は「買いの向き」で計算する(売りは上下を逆にする): 下がる線を上に抜ける → 上から戻って触れる → 買い。

組:
  A  線は入る足。上の足の向き(M166)へ抜ける。利確は上の足の押しが始まった所
  B  線は上の足。上の足の向きに逆らって抜けた(入る時もまだ向きは変わっていない)。CORE K08 に反する。未決。足さない
  C  B と同じ抜けで、入る時には上の足の向きが抜けた方へ変わっている
  X  抜ける前に向きが変わっていた上の足の線(A〜C のどれでもない。入りは作らず、段の数だけ)
B・C の利確は、抜けた後・戻る前に付けた一番先(元の「抜けた線に戻る」と同じ)。

使い方: python slant.py run 出力フォルダ [組] / python slant.py tables 出力フォルダ 元の一覧フォルダ /
        python slant.py pics 出力フォルダ"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import data as D
import filters as F
import ground as G      # src を sys.path に足し、線の関数と所有者の数字を持つ
import scan as S
import tables as T

PERIODS = G.PERIODS
READINGS = ("asis", "strict", "first", "first_k28")
# first = 1つ目の端から抜けの足の前まで、終値が1本も線を越えていない線だけ(幅なし)。first_k28 = 同じ(ATR×0.3 の幅で数える)。
# 線は asis と同じ関数の全部の候補。生きている線だけを残してから、急な順に上から3本。
ALIVE = dict(first=0.0, first_k28=S.P["margin"])
SCALES = (2, 5, 10)     # pivots_v2 の micro・swing・major
BIG = (("H4", "M15"), ("H1", "M15"))
SMALL = (("H1", "M5"), ("M15", "M5"), ("M15", "M1"))
SIZE = {f"{h}>{l}": ("big" if (h, l) in BIG else "small") for h, l in BIG + SMALL}
STAGES = ("1 抜けうる足で作った線(本)", "2 抜けた(線と足の組。実体の終値 ATR×0.3 と次の足)", "3 その線の最初の抜け", "4 離れてから線に戻った",
          "5 反発の足が出た(向きの決まりを通った)", "6 損切りが置ける(Xは除く)", "7 押しが終わっていない・指標・急な値動き・158円帯", "8 利益が損の2倍以上")


class Pivots:
    """detect_multi_scale_pivots の山(買いの向き)を、系列全体で先に作る。窓の中で同じ物になる(試験で確かめる)。"""

    def __init__(self, h, l):
        n = len(h)
        self.h = h
        self.mask, self.amp = [], []
        for k in SCALES:
            mx, mn, lower = np.zeros(n), np.zeros(n), np.zeros(n, bool)
            ok = np.zeros(n, bool)
            amp = np.zeros(n)
            if n >= 2 * k + 1:
                w = np.lib.stride_tricks.sliding_window_view(h, 2 * k + 1)
                c = h[k:n - k]
                ok[k:n - k] = (w.max(axis=1) <= c) & (w.min(axis=1) < c)
                amp[k:n - k] = c - np.lib.stride_tricks.sliding_window_view(l, 2 * k + 1).min(axis=1)
            self.mask.append(ok)
            self.amp.append(amp)

    def window(self, a, n, atr_w):
        """窓 [a, n) の山。(系列の位置, 重みの段 0=micro)。右に k 本そろった物だけ。"""
        found = {}
        for s, k in enumerate(SCALES):
            x, y = a + k, n - k
            if y <= x:
                continue
            for i in (np.nonzero(self.mask[s][x:y] & (self.amp[s][x:y] >= 0.5 * atr_w))[0] + x).tolist():
                found[i] = s
        return sorted(found.items())


class Window:
    """live/atr.py の atr(窓, 14) を配列で。"""

    def __init__(self, h, l, c, period=14):
        pc = np.r_[c[:1], c[:-1]]
        self.tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
        self.hl, self.p = h - l, period
        self.w = ((period - 1) / period) ** np.arange(2000)

    def atr(self, a, n):
        p = self.p
        if n - a < p:
            return 0.0
        seed = (self.hl[a] + self.tr[a + 1:a + p].sum()) / p
        m = n - a - p
        return float(seed * self.w[m] + (self.tr[a + p:n] * self.w[:m][::-1]).sum() / p)


class Frame:
    """線を引く足(買いの向き)。"""

    def __init__(self, B, pip):
        self.B, self.pip = B, pip
        self.piv = Pivots(B.h, B.l)
        self.atr = Window(B.h, B.l, B.c)

    def lines(self, n, period):
        """閉じた足 n-period..n-1 だけの下がる線と上がる線。読みごとに上から3本。
        戻り値: {読み: [dict(a, b, y0, g, pivots)]}。位置は系列の番号。pivots は使った山の右の確定の足の最大。"""
        a = max(0, n - period)
        out = {r: [] for r in ("asis", "strict", "every")}
        atr_w = self.atr.atr(a, n)
        if not atr_w > 0:
            return out
        found = self.piv.window(a, n, atr_w)
        if len(found) < 3:
            return out
        h, pip = self.B.h, self.pip
        scale = {i - a: s for i, s in found}
        pivots = [dict(index=i - a, price=float(h[i]), kind="HIGH", scale=("micro", "swing", "major")[s])
                  for i, s in found]
        every = G.detect_extreme_anchored_trendline(
            pivots, kind="HIGH", tolerance_pip=max(0.5, atr_w / pip * G.TOL_MULT), pip_size=pip, top_k=10 ** 6,
            **G.OWNER_LINE)
        last = max(i + SCALES[0] for i, _ in found)          # 一番新しい山が確定した足(左右2本)
        rec = lambda t: dict(a=a + t.start_index, b=a + t.end_index, y0=t.start_price,
                             g=t.slope_pip_per_bar * pip, pivots=last)

        def beyond_not_counted(t):
            w = 0.0
            for i, price in t.touches:
                if t.start_index < i < t.end_index and \
                        price - (t.intercept_price + t.slope_pip_per_bar * pip * i) <= 1e-9:
                    w += G.OWNER_LINE["swing_weight"] if scale[i] else G.OWNER_LINE["micro_weight"]
            return w >= G.OWNER_LINE["min_additional_touches"]

        out["asis"] = [rec(t) for t in every[:G.TOP_K]]
        strict = []
        for t in every:
            if len(strict) == G.TOP_K:
                break
            if beyond_not_counted(t):
                strict.append(rec(t))
        out["strict"] = strict
        out["every"] = [rec(t) for t in every]
        return out

    def possible(self, b, period, margin):
        """足 b が、どれかの線を上に抜けうるか(抜けうる足を先にしぼるだけ。線の作りは変えない)。"""
        a = max(0, b - period)
        ids = np.nonzero(self.piv.mask[0][a + 2:b - 2])[0] + a + 2
        if len(ids) < 2:
            return False
        h = self.B.h
        atr_w = self.atr.atr(a, b)
        keep = self.piv.amp[0][ids] >= 0.5 * atr_w
        for s in (1, 2):
            k = SCALES[s]
            keep |= self.piv.mask[s][ids] & (ids >= a + k) & (ids < b - k) & (self.piv.amp[s][ids] >= 0.5 * atr_w)
        ids = ids[keep]
        if len(ids) < 2:
            return False
        i0 = ids[int(np.argmax(h[ids]))]
        j = ids[ids >= i0 + G.OWNER_LINE["min_duration_bars"]]
        if not len(j):
            return False
        g = (h[j] - h[i0]) / (j - i0)
        now, prev = h[i0] + g * (b - i0), h[i0] + g * (b - 1 - i0)
        c, at = self.B.c, self.B.a
        return bool(c[b] > now.min() + margin * at[b] and c[b - 1] <= prev.max() + margin * at[b - 1])


def value(ln, x):
    return ln["y0"] + ln["g"] * (x - ln["a"])


def confirmed_break(B, ln, u, margin):
    """CORE K28: 足 u の終値が線を ATR×margin 越え、前の足は越えておらず、次の足が同じ向きで続く。"""
    return (B.c[u] > value(ln, u) + margin * B.a[u] and B.c[u - 1] <= value(ln, u - 1) + margin * B.a[u - 1]
            and B.c[u + 1] > B.c[u] and B.c[u + 1] > B.o[u + 1])


def alive(A, ln, b, margin):
    """1つ目の端の次の足から抜けの足の前まで、終値が線(+ATR×margin)を越えた足が無い。"""
    i = np.arange(ln["a"] + 1, b)
    return not (A.c[i] > value(ln, i) + margin * A.a[i]).any()


def exact_rr(ctx, r, e, stop_ref, top_i, level, height):
    """利益2倍は丸める前の値で見る(scan.row は小数3けたに丸めるので 1.9996 が通る)。前の丸めた値は rr_round に残す。
    9けたの丸めは小数の計算の誤差を消すだけ。"""
    L = ctx.L
    a = L.a[e] if ctx.p["buf_atr"] == "ltf" else ctx.H.a[int(ctx.j[e])]
    entry = L.c[e]
    risk = entry - (stop_ref - ctx.p["buf"] * a)
    r["rr_round"] = r["rr_top"]
    r["rr_top"] = round(float((L.h[top_i] - entry) / risk), 9)
    if height == height:
        r["rr_height"] = round(float((level + height - entry) / risk), 9)
    return r


SEP = 3                                  # 端と互いから3本より離れた触れだけを1回と数える
SEP_W = dict(sep_touches=0.6, sep_touches_03=0.3, sep_touches_01=0.1)   # 0.6 = 受け取った関数の幅(ATR×)


def separate_touches(high, atr, line, a, b, w, extra=()):
    """a と b の間(extra=(始め, 終わり) があればその範囲で a・b の近くを除く)で、高値が線の ATR×w 以内に来た回数。"""
    lo, hi = extra if extra else (a, b)
    i = np.arange(max(lo, 0), hi + 1)
    i = i[(np.abs(i - a) > SEP) & (np.abs(i - b) > SEP)]
    if not len(i):
        return 0
    k = i[high[i] >= line(i) - w * atr[i]]
    return int(1 + (np.diff(k) > SEP).sum()) if len(k) else 0


class Slant(S.Shapes):
    """1つの足の組・向き。scan.Shapes からは「上の足の押しが始まった所」と行の作り方を使う。"""

    def __init__(self, mk, htf, ltf, s, news, frame):
        super().__init__(mk, htf, ltf, s, dict(S.P), news)
        self.frame = frame                                  # "ltf"=組 A / "htf"=組 B・C
        self.A = self.L if frame == "ltf" else self.H
        self.F = Frame(self.A, D.pip_size(mk.pair))

    def row(self, method, etype, pattern, e, stop_ref, top_i, low_i, level, break_i, more):
        r = super().row(method, etype, pattern, e, stop_ref, top_i, low_i, level, break_i, more)
        return r and exact_rr(self, r, e, stop_ref, top_i, level, float("nan"))

    def breaks(self, funnel, first_bar=None, last_bar=None):
        """抜けた線。足 b の抜けは、足 b-1 までで作った線だけを見る。"""
        A, m = self.A, self.p["margin"]
        n = len(A.c)
        up = np.r_[False, (A.c[1:] > A.c[:-1]) & (A.c[1:] > A.o[1:]), ]
        nxt = np.r_[up[1:], False]                          # 次の足が続く
        first = max(int(np.searchsorted(A.t, np.datetime64(D.COUNT_FROM))), 2)
        first = first if first_bar is None else max(first, first_bar)
        last = n - 1 if last_bar is None else min(n - 1, last_bar)
        cand = np.nonzero(nxt[first:last] & np.isfinite(A.a[first:last]))[0] + first
        if self.frame == "ltf":
            cand = cand[self.st[self.j[cand]] == 1]         # A: 抜けの時も上の足の向き
        for period in PERIODS:
            for b in cand.tolist():
                if not self.F.possible(b, period, m):
                    continue
                got = self.F.lines(b, period)
                for reading in READINGS:
                    k = (period, reading)
                    if reading in ALIVE:
                        use = [ln for ln in got["every"] if ln["g"] < 0 and alive(A, ln, b, ALIVE[reading])][:G.TOP_K]
                    else:
                        use = got[reading]
                    for ln in use:
                        if not ln["g"] < 0:                 # 自分の側の線だけ(買い=下がる線)
                            continue
                        funnel[k][0].add((ln["a"], ln["b"]))
                        if not confirmed_break(A, ln, b, m):
                            continue
                        funnel[k][1].add((ln["a"], ln["b"], b))
                        if any(confirmed_break(A, ln, u, m) for u in range(ln["b"] + 1, b)):
                            continue
                        funnel[k][2].add((ln["a"], ln["b"], b))
                        yield period, reading, b, ln

    def group(self, b, u):
        """入る足 u の組。A は None=入らない。"""
        now = self.st[self.j[u]]
        if self.frame == "ltf":
            return "A" if now == 1 else None
        if self.st[b - 1] != -1:
            return "X"
        return "B" if now == -1 else "C" if now == 1 else None

    def follow(self, period, reading, b, ln, funnel):
        """抜けた後: 線から離れ、戻って触れ、bounce 本以内に反転の足。scan.Lines.run と同じ幅を使う。"""
        L, A, p = self.L, self.A, self.p
        k, key = (period, reading), (ln["a"], ln["b"], b)
        aH = A.a[b]
        if self.frame == "ltf":
            start, end = b + 2, b + 2 + p["wait"]
            x0 = b
        else:
            start = int(np.searchsorted(L.t, A.end[b + 1]))
            last = b + 1 + p["wait"]
            end = int(np.searchsorted(L.end, A.end[last], side="right")) if last < len(A.c) else len(L.c)
            x0 = int(np.searchsorted(L.t, A.t[b]))
        end = min(end, len(L.c))
        if start >= end or start <= x0:
            return []

        def line(u):
            if self.frame == "ltf":
                return value(ln, u)
            j = int(self.own[u])                            # 入る足 u が入っている上の足
            part = (L.t[u] - A.t[j]) / (A.end[j] - A.t[j])
            return value(ln, j + min(max(float(part), 0.0), 1.0))

        top_i = x0 + int(np.argmax(L.h[x0:start]))
        departed = any(A.h[i] - value(ln, i) >= p["depart"] * aH for i in (b, b + 1))
        in_ep, touch_no, done, ep_top_i, last_touch, rows = False, 0, False, 0, 0, []
        came_back = 0
        ep_top = 0.0
        for u in range(start, end):
            a, lv = L.a[u], line(u)
            if L.c[u] < lv - p["back"] * aH:                # 抜け返した: 終わり
                break
            if not in_ep:
                if L.h[u] > L.h[top_i]:
                    top_i = u
                if departed and L.l[u] <= lv + p["touch"] * a:
                    in_ep, done, last_touch, ep_top_i, ep_top = True, False, u, top_i, L.h[top_i]
                    touch_no, came_back = touch_no + 1, u
                    funnel[k][3].add(key)
                elif L.h[u] - lv >= p["depart"] * aH:
                    departed = True
            if not in_ep:
                continue
            if L.l[u] <= lv + p["touch"] * a:
                last_touch = u
            if L.h[u] > ep_top:
                in_ep, departed, top_i = False, True, u
                continue
            if not done and touch_no <= 2 and u - last_touch <= p["bounce"] and L.c[u] > lv and u > ep_top_i:
                grp = self.group(b, u)
                if grp and F.candle(L, u):
                    funnel[k][4].add(key)
                    r = self.entry(grp, period, reading, b, ln, u, ep_top_i, touch_no, last_touch, lv, came_back, start, line)
                    if grp == "X":
                        done = True
                    elif r:
                        funnel[k][5].add(key)
                        rows.append(r)
                        done = True
            if L.h[u] - lv >= p["depart"] * aH and u != last_touch:
                in_ep, departed = False, True
        return rows

    def entry(self, grp, period, reading, b, ln, u, ep_top_i, touch_no, last_touch, lv, came_back, start, line):
        if grp == "X":
            return None
        L, A = self.L, self.A
        low_ret = ep_top_i + 1 + int(np.argmin(L.l[ep_top_i + 1:u + 1]))
        top_i = ep_top_i
        if grp == "A":
            top_i = int(self.top[u])                        # 上の足の押しが始まった所
            if top_i < 0 or top_i >= u:
                return None
        at = lambda i: str(pd.Timestamp(A.t[i]))
        # 戻りの形と、抜けの前の線の生き方(記録だけ)
        bar = (lambda x: x) if self.frame == "ltf" else (lambda x: int(self.own[x]))
        aH = A.a[b]
        away = max([A.h[i] - value(ln, i) for i in (b, b + 1)] + [L.h[x] - line(x) for x in range(start, came_back)])
        i = np.arange(ln["a"], b)
        v = value(ln, i)
        through = (np.minimum(A.o[i], A.c[i]) < v) & (v < np.maximum(A.o[i], A.c[i]))
        more = dict(height=np.nan, group=grp, period=period, reading=reading, frame=self.frame, touch_no=touch_no,
                    line_a=at(ln["a"]), line_b=at(ln["b"]), line_pivot_last=at(ln["pivots"]), break_bar=at(b),
                    break_time=str(pd.Timestamp(A.end[b])), line_known=str(pd.Timestamp(A.end[b - 1])),
                    y0=float(self.s * ln["y0"]), slope=float(self.s * ln["g"]), a_i=int(ln["a"]), b_i=int(ln["b"]),
                    brk_i=int(b), touch_i=int(last_touch),
                    target_break=float(self.s * L.h[ep_top_i]),
                    bars_to_touch=int(bar(came_back) - b), away_atr=float(away / aH),
                    body_share=float(through.mean()), closes_beyond=int((A.c[i[1:]] > v[1:]).sum()),
                    rr_break=float("nan"),
                    closed_through=int((A.c[ln["a"] + 1:b] > value(ln, np.arange(ln["a"] + 1, b))).any()))  # 前に終値が越えていた
        r = self.row("slant_ret", f"touch{touch_no}", "SLANT", u, L.l[low_ret], top_i, low_ret, lv, b, more)
        if not r:
            return None
        for name, w in SEP_W.items():
            r[name] = separate_touches(A.h, A.a, lambda i: value(ln, i), ln["a"], ln["b"], w)
        r["rr_break"] = round(float((L.h[ep_top_i] - self.s * r["entry"]) / (self.s * (r["entry"] - r["stop"]))), 3)
        r["opp_ret"] = r["opp"]
        if grp == "A":                                      # 機会 = 上の足の押しの一番先(元の一覧と同じ数え方)
            x = top_i + 1 + int(np.argmin(L.l[top_i + 1:u + 1]))
            r["opp"] = str(self.mk.low_minute(self.Lb, x, self.s))
        return r


def job(out, mk, htf, ltf, frame, news=None, first_bar=None, last_bar=None, save=True):
    name = f"{mk.pair}_{htf}-{ltf}_{frame}"
    funnel = {(p, r): [set() for _ in range(6)] for p in PERIODS for r in READINGS}
    total = {k: [0] * 6 for k in funnel}
    rows = []
    news = news or F.News(mk.pair)
    for s in (1, -1):
        sl = Slant(mk, htf, ltf, s, news, frame)
        fn = {k: [set() for _ in range(6)] for k in funnel}
        for period, reading, b, ln in sl.breaks(fn, first_bar, last_bar):
            rows += sl.follow(period, reading, b, ln, fn)
        for k in fn:
            total[k] = [t + len(x) for t, x in zip(total[k], fn[k])]
    d = pd.DataFrame(rows)
    if len(d):
        d = d.sort_values(["time", "side", "period", "reading", "break_time", "line_a", "line_b"], kind="stable") \
             .drop_duplicates(["period", "reading", "group", "side", "time"]).reset_index(drop=True)
    fr = pd.DataFrame([dict(ladder=f"{htf}>{ltf}", frame=frame, period=p, reading=r,
                            **{STAGES[i]: total[p, r][i] for i in range(6)}) for p, r in funnel])
    if save:
        d.to_pickle(Path(out) / f"{name}.pkl")
        fr.to_pickle(Path(out) / f"{name}_funnel.pkl")
    return d, fr


def _job(a):
    out, htf, ltf, frame = a
    if not (Path(out) / f"USDJPY_{htf}-{ltf}_{frame}_funnel.pkl").exists():
        job(out, D.Market(), htf, ltf, frame)
    return f"{htf}>{ltf} {frame}"


def run(out, only=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(str(out), h, l, f) for h, l in BIG + SMALL for f in ("htf", "ltf")]
    if only:
        jobs = [j for j in jobs if f"{j[1]}-{j[2]}_{j[3]}" in only.split(",")]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 3))) as ex:
        for name in ex.map(_job, jobs):
            print(name, flush=True)


# ---------------------------------------------------------------- 表

GROUPS = {"A": "A 押しの線が上の足の向きへ抜けた", "B": "B 未決(上の足の向きに逆らう。K08。足さない)",
          "C": "C 上の足の向きが変わった後"}
FRAME_SETS = {"大: 4時間→15分": (("H4>M15",), "big"), "大: 1時間→15分": (("H1>M15",), "big"),
              "大: 2組を合わせて": (("H4>M15", "H1>M15"), "big"),
              "小: 1時間→5分": (("H1>M5",), "small"), "小: 15分→5分": (("M15>M5",), "small"),
              "小: 15分→1分": (("M15>M1",), "small"),
              "小: 5分で入る2組を合わせて": (("H1>M5", "M15>M5"), "small"),
              "小: 3組を合わせて": (("H1>M5", "M15>M5", "M15>M1"), "small")}
RR = {"rr2": "rr_top", "no_rr": None}


def load(out, method="slant"):
    parts = [pd.read_pickle(p) for p in sorted(Path(out).glob("USDJPY_*_?tf.pkl"))]
    return pd.concat([x for x in parts if len(x)], ignore_index=True)


def passed(d, rr="rr_top"):
    return T.gate(d, **dict(T.BASE, rr=rr))


def base_lists(cache_dir):
    """元の一覧(重なりを除く前の 反転・抜けた線に戻る・押しの終わりの旗三角)。大と小に分ける。"""
    cache = T.Cache(cache_dir)
    lad = dict(big=("H4>M15", "H1>M15"), small=("H1>M5", "M15>M5", "M15>M1"))
    return {k: T.base_rows(cache, v) for k, v in lad.items()}


def new_flags(d, base):
    """元の一覧に同じ機会(向きと押しの底の1分足)がある / 同じ足(向きと時刻)もある。"""
    opp = set(zip(base.side, base.opp))
    bar = set(zip(base.side, base.time))
    old_opp = np.array([(r.side, r.opp) in opp or (r.side, r.opp_ret) in opp for r in d.itertuples()], bool)
    old_bar = np.array([(r.side, r.time) in bar for r in d.itertuples()], bool)
    return old_opp, old_bar


def numbers(d, span, size, base, **label):
    d = T.once_bar(d) if len(d) else d
    if len(d) and "opp_ret" not in d:
        d = d.assign(opp_ret=d.opp)
    out = T.count(d, span, size, **label) if len(d) else dict(label, entries=0, opportunities=0, first_per_pullback=0,
                                                              weeks_none=span[1], owner_goal=T.GOAL[size])
    if len(d):
        old_opp, old_bar = new_flags(d, base)
        new = d[~old_opp]
        if "closed_through" in d:                           # 斜めの線の入りだけにある列
            out.update(line_never_closed_through_opportunities=T.opps(d[d.closed_through == 0]))
        out.update(entries_also_in_base_same_pullback=int(old_opp.sum()), entries_also_in_base_same_bar=int(old_bar.sum()),
                   new_entries=len(new), new_opportunities=T.opps(new), new_opp_per_week=round(T.opps(new) / span[1], 2),
                   new_opp_per_day=round(T.opps(new) / span[0], 3))
    return out


def tables(out, cache_dir):
    d = load(out)
    span = D.Market().span()
    base = base_lists(cache_dir)
    rows = []
    for fname, (ladders, size) in FRAME_SETS.items():
        for g, gname in GROUPS.items():
            for period in PERIODS:
                for reading in READINGS:
                    x = d[d.ladder.isin(ladders) & (d.group == g) & (d.period == period) & (d.reading == reading)]
                    for rname, rr in RR.items():
                        rows.append(numbers(passed(x, rr), span, size, base[size], frame=fname, group=gname,
                                            period=period, reading=reading,
                                            reward="利益が損の2倍以上" if rr else "利益の決まり無し(参考)"))
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    counts = pd.DataFrame(rows)
    save(counts, "slant_counts.csv")
    head = counts[(counts.reward == "利益が損の2倍以上") &
                  counts.frame.isin(["大: 2組を合わせて", "小: 5分で入る2組を合わせて", "小: 3組を合わせて"])]
    cols = ["frame", "group", "period", "reading", "owner_goal", "entries", "opportunities", "first_per_pullback",
            "opp_per_week", "opp_per_day", "weeks_none", "new_entries", "new_opportunities", "new_opp_per_week",
            "new_opp_per_day"]
    save(head[cols], "slant_headline.csv")
    save(returns(passed(d), span), "slant_returns.csv")
    touch = []
    f = passed(d)
    f = f[(f.period == G.USE) & (f.reading == "first") & (f.group == "A")]
    for fname in ("大: 2組を合わせて", "小: 5分で入る2組を合わせて", "小: 3組を合わせて"):
        ladders, size = FRAME_SETS[fname]
        for cut, col in TOUCH_CUTS:
            x = f[f.ladder.isin(ladders)]
            x = x if col is None else x[x[col] >= 2]
            touch.append(numbers(x, span, size, base[size], frame=fname, cut=cut))
    save(pd.DataFrame(touch), "slant_touches.csv")

    fun = pd.concat([pd.read_pickle(p) for p in sorted(Path(out).glob("USDJPY_*tf_funnel.pkl"))], ignore_index=True)
    out_rows = []
    for r in fun.to_dict("records"):
        x = d[(d.ladder == r["ladder"]) & (d.frame == r["frame"]) & (d.period == r["period"]) & (d.reading == r["reading"])]
        groups = ("A",) if r["frame"] == "ltf" else ("B", "C")
        for g in groups:
            y = x[x.group == g]
            out_rows.append(dict(r, group=g, entries_stop_ok=len(y), entries_after_no_trade_rules=len(passed(y, None)),
                                 entries_rr2=len(passed(y))))
    cols = {"entries_after_no_trade_rules": STAGES[6], "entries_rr2": STAGES[7], "entries_stop_ok": "6' 組ごとの行"}
    save(pd.DataFrame(out_rows).rename(columns=cols), "slant_funnel.csv")

    keep = passed(d)
    base_cols = ["ladder", "group", "period", "reading", "side", "time", "etype", "entry", "stop", "target", "rr_top",
                 "rr_break", "line", "break_time", "line_a", "line_b", "opp", "opp_ret", "top_time", "stop_pips",
                 "daily_against", "closed_through", "bars_to_touch", "away_atr", "body_share", "closes_beyond"]
    keep = keep[base_cols].copy()
    flags = [new_flags(keep[[SIZE[x] == s for x in keep.ladder]], base[s]) for s in ("big", "small")]
    for n, col in enumerate(("in_base_same_pullback", "in_base_same_bar")):
        keep[col] = 0
        for s, f in zip(("big", "small"), flags):
            keep.loc[[SIZE[x] == s for x in keep.ladder], col] = f[n].astype(int)
    # 一覧は大きい波と、小さい波は 60本・asis だけ(大きさのため。数は slant_counts.csv に全部)
    keep = keep[[SIZE[x] == "big" or (p == G.USE and r in ("asis", "first")) for x, p, r in zip(keep.ladder, keep.period, keep.reading)]]
    save(keep, "slant_entries.csv")


WITHIN = (5, 10, 20, 48)


def returns(d, span):
    """戻りの幅と、抜けの前の線の状態(読みごと)。どれも決めない。"""
    rows = []
    for fname in ("大: 2組を合わせて", "小: 5分で入る2組を合わせて", "小: 3組を合わせて"):
        ladders, size = FRAME_SETS[fname]
        for g in GROUPS:
            for period in PERIODS:
                for reading in READINGS:
                    x = d[d.ladder.isin(ladders) & (d.group == g) & (d.period == period) & (d.reading == reading)]
                    if not len(x):
                        continue
                    x = T.once_bar(x)
                    r = dict(frame=fname, group=g, period=period, reading=reading, entries=len(x),
                             opportunities=T.opps(x), body_share_mean=round(float(x.body_share.mean()), 3),
                             body_share_median=round(float(x.body_share.median()), 3),
                             closes_beyond_median=float(x.closes_beyond.median()),
                             lines_with_no_close_beyond=round(float((x.closes_beyond == 0).mean()), 3))
                    for col in ("bars_to_touch", "away_atr"):
                        for q, tag in ((0.1, "p10"), (0.25, "p25"), (0.5, "median"), (0.75, "p75"), (0.9, "p90")):
                            r[f"{col}_{tag}"] = round(float(x[col].quantile(q)), 2)
                    for n in WITHIN:
                        y = x[x.bars_to_touch <= n]
                        r[f"within{n}_opportunities"] = T.opps(y) if len(y) else 0
                        r[f"within{n}_per_week"] = round(r[f"within{n}_opportunities"] / span[1], 2)
                        r[f"within{n}_per_day"] = round(r[f"within{n}_opportunities"] / span[0], 3)
                    rows.append(r)
    return pd.DataFrame(rows)


TOUCH_CUTS = (("今のまま", None), ("間の離れた触れ2回以上(ATR×0.6=関数の幅)", "sep_touches"),
              ("同 ×0.3", "sep_touches_03"), ("同 ×0.1", "sep_touches_01"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        run(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif cmd == "tables":
        tables(sys.argv[2], sys.argv[3])
