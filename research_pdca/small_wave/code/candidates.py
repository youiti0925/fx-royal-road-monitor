"""足の組1つぶんの候補の行を作る(抜けの次の足で入る / 戻ってから入る / 三尊)。
行の作り方だけで、決まりを掛けるのは rules.py。勝ち負けや、利確・損切りに届いたかは計算しない。
値段は「買いの向き」で計算し、行には元の向きで書く。"""
from types import SimpleNamespace

import numpy as np
import pandas as pd

import data
import shapes
import structure as S
import values as V


def ladders():
    """A03: {名前: (波の足, 入る足)}。"""
    out = {}
    for item in V.text("A03").split(";"):
        name, tf = item.split(":")
        out[name] = tuple(tf.split(">"))
    return out


def px(v):
    return round(float(v), data.DIGITS)


class Side:
    """入る足を買いの向きにそろえた配列。sign=-1 は上下を逆にした物。"""

    def __init__(self, bar, sign):
        d = bar if sign > 0 else S.mirror(bar)
        self.sign = sign
        self.o, self.h, self.l, self.c, self.a = (d[x].values.astype(float) for x in ("o", "h", "l", "c", "atr"))
        self.times, self.tend = bar.t.values, bar.end.values
        self.sh, self.sl = S.pivots(self.h, self.l, V.whole("A19"))


class Pair:
    """足の組。波の足の向き(押し安値を終値で割るまで同じ)と、入る足 t ごとの波・押し。"""

    def __init__(self, bars, name):
        self.name = name
        self.wave, self.entry = ladders()[name]
        self.wd = bars[self.wave].reset_index(drop=True)
        k = V.whole("A12")
        lf = S.low_first(self.wd, bars["M1"], k)
        self.state, ext = S.push_states(self.wd, k, lf)
        bar = bars[self.entry].reset_index(drop=True)
        self.D = {s: Side(bar, s) for s in (1, -1)}
        self.swings = {s: (S.mirror(self.wd) if s < 0 else self.wd) for s in (1, -1)}
        self.swings = {s: (d.h.values, d.l.values, *S.pivots(d.h.values, d.l.values, k)) for s, d in self.swings.items()}
        self.walk, self.recs = {}, {}
        lo, hi = V.nums("A16")
        for s in (1, -1):
            d = self.wd if s > 0 else S.mirror(self.wd)
            D = self.D[s]
            self.walk[s] = S.Wave(d, self.state == ("up" if s > 0 else "down"), ext, D.times, D.tend, D.h, D.l)
            out = {}
            for t, i0, s0, e5, low, ret, start, end in self.walk[s].walk():
                if lo <= ret <= hi and np.isfinite(D.a[t]):
                    out[t] = SimpleNamespace(i0=i0, s0=s0, e5=e5, low=low, ret=ret, start=start, end=end)
            self.recs[s] = out

    def wave_dir(self, s, times):
        """判断の時までに閉じた波の足の向き(+1: 入る向きと同じ)。"""
        n = np.searchsorted(self.wd.end.values, times, side="right")
        v = np.array([{"up": 1, "down": -1}.get(x, 0) for x in self.state])
        return np.where(n > 0, v[np.maximum(n - 1, 0)], 0) * s


def near_line(P, r):
    """近い線の利確: 波の足で左右 A12 本の、時間が一番新しい反対側の山(売りは谷)で、入る値段より先の物。AI の仮定(A104)。
    波の端より後に、閉じた足だけで決まった山が無ければ、波の端そのもの。戻り値: (値段, 名前, その足の始まりの時刻)。"""  # K57
    s, k = r["s"], V.whole("A12")
    D = P.D[s]
    h, _, hs, _ = P.swings[s]
    n = int(np.searchsorted(P.wd.end.values, D.tend[r["i"]], side="right"))
    t = P.wd.t.values
    ok = hs[(hs + k < n) & (t[hs] > D.times[r["end_i"]]) & (h[hs] > D.c[r["i"]])]
    if not len(ok):
        return r["wave_end"], "波の端", str(pd.Timestamp(D.times[r["end_i"]]))
    return px(s * h[ok[-1]]), "直近の山" if s > 0 else "直近の谷", str(pd.Timestamp(t[ok[-1]]))


def last_leg(P, r):
    """最後の上げ(下げ)だけの波の、始まりの値段と戻しの割合(所有者 M168「A は別に記録」)。記録だけで、決まりには使わない。
    始まり = 波の端の前に決まった最後の谷から、端までの一番安い所。big_wave/code/lastleg.py の Leg.foot と同じ決め方。"""  # K32
    s, k = r["s"], V.whole("A12")
    D = P.D[s]
    _, l, _, ls = P.swings[s]
    n = int(np.searchsorted(P.wd.end.values, D.tend[r["i"]], side="right"))
    e = min(int(np.searchsorted(P.wd.t.values, D.times[r["end_i"]], side="right")) - 1, n - 1)
    p = ls[ls < e - k]
    if not len(p):
        return None, None
    foot, end = float(l[p[-1]:e + 1].min()), s * r["wave_end"]
    return px(s * foot), round(float((end - D.l[r["low_i"]]) / (end - foot)), 4)


def stop_of(D, ref, t):
    """損切り: 形の端(構造の値段)の外 ATR×A18(所有者 M164)。"""  # K53 K54 K55
    return D.l[ref] - V.num("A18") * D.a[t]


def stop_traded(D, ref, t, stop):
    """形の端の足より後、判断の足 t までに、損切りの値段に触れたか。
    A128 の時は抜けを待つ時間が長くなるので、その時々の ATR で置いた損切りに触れた足があっても終わり。"""  # K53
    low = D.l[ref + 1:t + 1]
    if (low <= stop).any():
        return True
    return bool(V.on("A128") and (low <= D.l[ref] - V.num("A18") * D.a[ref + 1:t + 1]).any())


def stop_price(D, ref, t, extra):
    """損切りの値段。旗・三角・くさびは、形の端の外に加えて、反対側の線(支えの線)の外 ATR×A18 よりも内側に置かない(A123)。
    資料「ラインの明確な外側 (ATR×0.5以上の距離)」。旗などの線をトレンドラインと読むのは AI。戻り値: (値段, 何の外か)。"""  # K53
    stop = stop_of(D, ref, t)
    if "c1_i" in extra and V.on("A123"):
        c1, c2 = extra["c1_i"], extra["c2_i"]
        line = D.l[c1] + (D.l[c2] - D.l[c1]) / (c2 - c1) * (t - c1)
        x = line - V.num("A18") * D.a[t]
        if x < stop:
            return x, "反対側の線の外"
    return stop, "形の中の一番端の外" if "c1_i" in extra else None


def stop_name(form, sign):
    """損切りがどの構造の外か。"""  # K53
    if form == "HS":
        return "右肩の外"
    return "押しの底(谷)の外" if sign > 0 else "戻りの天井(山)の外"


def make_row(P, s, t, wave, ref, level, form, **extra):
    """入り1件。利確は波の端(直近の高値・安値)。損切りの値段に先に届いた形には dead0 の印。"""  # K52 K57
    D = P.D[s]
    entry = D.c[t]
    stop, outside = stop_price(D, ref, t, extra)
    if not entry > stop:
        return None
    rv = lambda v: px(s * v)
    return dict(stop_name=outside or stop_name(form, s), side="long" if s > 0 else "short", s=s, ladder=P.name, form=form, i=int(t), time=str(pd.Timestamp(D.tend[t])),
                start_p=int(wave.i0), start_i=int(wave.s0), end_i=int(wave.e5), low_i=int(wave.low), ref_i=int(ref),
                retrace=round(float(wave.ret), 4), wave_start=rv(wave.start), wave_end=rv(wave.end), entry=rv(entry),
                stop=rv(stop), level=rv(level), dead0=stop_traded(D, ref, t, stop), **extra)


# ---------------------------------------------------------------- 抜け(1点の首の線・旗や三角)
def broke(D, t, level):
    """終値で ATR×A17 以上抜けた(K28)。"""  # K28
    return bool(D.c[t] > level + V.num("A17") * D.a[t])


def valid_breaks(D, idx, t, down=False, extra=False):
    """終値が線を越えた足 idx のうち、抜けと数える足。K28(A128): 次の足が同じ向きに続いた物だけ。次の足は判断の足 t まで。
    A128 off(前の作り)は全部。extra は抜けの線以外の所(戻りの失敗・旗の反対の線。A133 off なら前の作り)。"""  # K28
    if not V.on("A128") or (extra and not V.on("A133")):
        return idx
    idx = np.asarray(idx, int)
    idx = idx[(idx + 1 <= t) & (idx + 1 < len(D.c))]
    if not len(idx):
        return idx
    k, n = (-1 if down else 1), idx + 1                        # continued() と同じ条件をまとめて見る
    past = D.c[idx] if V.text("A97") == "beyond" else D.o[n]
    return idx[(k * D.c[n] > k * past) & (k * D.c[n] > k * D.o[n])]


def crossed(D, t, line_t, line_before):
    """抜けの足は、線を「越えた」足だけ(A134)。margin = 前の終値が、線の先 ATR×A17 より外に出ていない。
    inside = 前の終値が線の内側(数える読み)。off = 55回目より前の作り(外にいた足でも数える)。"""  # K28
    mode = V.text("A134")
    assert mode in ("margin", "inside", "off")
    if mode == "off":
        return True
    past = line_before + (V.num("A17") * D.a[t - 1] if mode == "margin" else 0.0)
    return bool(D.c[t - 1] <= past)


def neck_between(D, first, last):
    """2つの底の間の本当の一番高い足(A135)。"""  # K33
    return first + 1 + int(np.argmax(D.h[first + 1:last]))


def any_broke(D, i, t, level):
    return bool(len(valid_breaks(D, i + np.nonzero(D.c[i:t] > level + V.num("A17") * D.a[i:t])[0], t)))


def higher_low(D, t, wave):
    """C3: 底 → 戻り → それより高い底 → その間の高値を終値で抜けた(底は2つ。「三回の底」ではない。名前は rules.shape_name)。"""
    L, k, sl = wave.low, V.whole("A19"), D.sl
    x = int(np.searchsorted(sl, L, side="right"))
    m = None
    while x < len(sl) and sl[x] + k <= t:
        i = int(sl[x])
        if D.l[i] > D.l[L] and i >= L + 2:
            m = i
            break
        x += 1
    if m is None:
        return None
    nb = L + 1 + int(np.argmax(D.h[L + 1:m]))
    low3 = nb + 1 + int(np.argmin(D.l[nb + 1:t + 1]))
    while V.on("A135") and neck_between(D, L, low3) != nb:         # 首は、2つの底の間の一番高い所(後の底が動けば取り直す)
        nb = neck_between(D, L, low3)
        low3 = nb + 1 + int(np.argmin(D.l[nb + 1:t + 1]))
    level = D.h[nb]
    if not broke(D, t, level) or not crossed(D, t, level, level) or any_broke(D, nb + 1 if V.on("A136") else m + k, t, level):
        return None
    if not D.l[low3] > D.l[L]:
        return None
    return dict(level=level, a1=nb, low3_i=low3)


def double_bottom(D, t, wave):
    """C2: 押しの底の手前の高値(首)を終値で抜けた。"""
    e5, L, sh = wave.e5, wave.low, D.sh
    x = int(np.searchsorted(sh, L)) - 1
    if x < 0 or sh[x] <= e5 or sh[x] + V.whole("A19") > t:
        return None
    m = int(sh[x])
    if V.on("A135"):                                               # 手前に同じ高さの底がある時(二番底)は、2つの底の間の一番高い所
        while True:
            run_ = D.sl[np.searchsorted(D.sl, e5, side="right"):np.searchsorted(D.sl, m)]
            first = run_[np.abs(D.l[run_] - D.l[L]) <= V.num("A22") * D.a[t]]
            nb = neck_between(D, int(first[-1]), L) if len(first) else m
            if nb == m:
                break
            m = nb
    level = D.h[m]
    if not broke(D, t, level) or not crossed(D, t, level, level) or any_broke(D, m + 1 if V.on("A136") else L + 1, t, level):
        return None
    return dict(level=level, a1=m, low3_i=-1)


def breaks(P, ts):
    """抜けの足(線ごとの最初の抜け)の行。ts = [(向き, t)]。"""  # K33
    detect = shapes.Detector()
    piv = {s: shapes.swing_pivots(P.D[s].h, P.D[s].l) for s in (1, -1)}
    rows = []
    for s, t in ts:
        D, r = P.D[s], P.recs[s][t]
        for form, fn in (("C3", higher_low), ("C2", double_bottom)):
            x = fn(D, t, r)
            if x:
                row = make_row(P, s, t, r, r.low, x["level"], form, low3_i=x["low3_i"], a1=x["a1"], etype="抜け")
                if row:
                    rows.append(row)
        hit = detect(D.h, D.l, D.c, D.a, *piv[s], t, r.e5, r.end - r.start,
                     valid=lambda idx, down=False: valid_breaks(D, idx, t, down, extra=down))
        if hit:
            line = D.h[hit["s"]] + (D.h[hit["b"]] - D.h[hit["s"]]) / (hit["b"] - hit["s"]) * (t - hit["s"])
            row = make_row(P, s, t, r, hit["low_bar"], line, "SH", low3_i=-1, a1=-1, shape=hit["shape"], etype="抜け",
                           s_i=hit["s"], b_i=hit["b"], c1_i=hit["c1"], c2_i=hit["c2"])
            if row:
                rows.append(row)
    return rows


# ---------------------------------------------------------------- 三尊(逆三尊)
def shoulders(l, sh, sl, s0, c0, c1, last):
    """山と谷を交互にした時の、頭の両どなりの谷。"""
    H = sh[np.searchsorted(sh, s0 + 1):np.searchsorted(sh, last, side="right")]
    Lw = sl[np.searchsorted(sl, s0 + 1):np.searchsorted(sl, last, side="right")]
    a, b = H[H < c0], H[H > c1]
    if not len(a) or not len(b):
        return None
    lo, ro = Lw[Lw < a[-1]], Lw[Lw > b[0]]
    if not len(lo) or not len(ro):
        return None
    deepest = lambda run: int(run[np.argmin(l[run])])
    p = a[a < lo[-1]]
    p1 = deepest(lo[lo > p[-1]] if len(p) else lo)
    q = b[b < ro[-1]]
    return p1, deepest(ro[ro > q[-1]])


def hs_points(D, wave, t):
    """判断の足 t で三尊の形ができていれば (左肩, 首1, 首2, 右肩)。首の点は両どなりの肩より上。"""  # K35
    h, l, a, sh, sl = D.h, D.l, D.a, D.sh, D.sl
    e5, A = wave.e5, wave.low
    last = t - V.whole("A19")
    if last < A:
        return None
    lows = sl[np.searchsorted(sl, e5 + 1):np.searchsorted(sl, last, side="right")]
    if len(lows) < 2:
        return None
    gap = V.whole("A44")
    near = lows[l[lows] - l[A] <= V.num("A21") * a[A]]
    c0, c1 = (min(A, near[0]), max(A, near[-1])) if len(near) else (A, A)
    if c1 - c0 >= gap:                       # 頭が2つ以上に分かれている = 二重・三重の底
        return None
    two = shoulders(l, sh, sl, e5, c0, c1, last)
    if two is None or two[1] - two[0] < gap:
        return None
    p1, p2 = two
    hs = sh[np.searchsorted(sh, p1 + 1):np.searchsorted(sh, p2)]
    x, y = hs[hs < c0], hs[hs > c1]
    if not len(x) or not len(y):
        return None
    n1, n2 = int(x[np.argmax(h[x])]), int(y[np.argmax(h[y])])
    if not (h[n1] > l[p1] and h[n2] > l[p2]):
        return None
    return p1, n1, n2, p2


def hs_breaks(P, ts):
    """三尊の首(2点の線)を右の肩の後で最初に終値で抜けた足。"""  # K28 K33
    brk, lo_len, hi_len = V.num("A17"), V.whole("A45"), V.whole("A46")
    rows = []
    for s, t in ts:
        D, r = P.D[s], P.recs[s][t]
        pts = hs_points(D, r, t)
        if pts is None:
            continue
        p1, n1, n2, p2 = pts
        h, c, a = D.h, D.c, D.a
        m = (h[n2] - h[n1]) / (n2 - n1)
        line = h[n1] + m * (t - n1)
        if not (c[t] >= line + brk * a[t] and lo_len <= t - p1 <= hi_len) or not crossed(D, t, line, h[n1] + m * (t - 1 - n1)):
            continue
        if V.on("A137") and (c[p2 + 1:t + 1] < D.l[p2]).any():     # 右肩を終値で割った形は終わり
            continue
        k = np.arange(n2 + 1 if V.on("A136") else p2 + 1, t)
        if len(k) and len(valid_breaks(D, k[c[k] >= h[n1] + m * (k - n1) + brk * a[k]], t)):
            continue
        row = make_row(P, s, t, r, p2, line, "HS", low3_i=p2, a1=n1, etype="抜け", hs_p1=p1, hs_n1=n1, hs_n2=n2, hs_p2=p2)
        if row:
            rows.append(row)
    return rows


# ---------------------------------------------------------------- 入り方2つ
def continued(D, t, down=False):
    """抜けの足 t の次の足が、抜けた向きの色で、抜けた足の終値より先で閉じたか(資料「次足の方向継続(フェイク除外)」)。down = 下への抜け。"""  # K28
    n = t + 1
    if n >= len(D.c):
        return False
    k = -1 if down else 1
    past = D.c[t] if V.text("A97") == "beyond" else D.o[n]      # color: 向きの色ならよい
    return bool(k * D.c[n] > k * past and k * D.c[n] > k * D.o[n])


def next_bar(P, r):
    """抜けた次の足が入る向きの色で、抜けた足の終値より先で閉じたら、その足の終わりで入る(K28)。"""  # K28
    s = r["s"]
    D = P.D[s]
    t, n = r["i"], r["i"] + 1
    if not continued(D, t):
        return None
    entry = D.c[n]
    stop, outside = stop_price(D, r["ref_i"], n, r)
    if not entry > stop:
        return None
    rv = lambda v: px(s * v)
    dead = bool(r["dead0"] or stop_traded(D, r["ref_i"], n, stop))
    return dict(r, i=n, time=str(pd.Timestamp(D.tend[n])), entry=rv(entry), stop=rv(stop), dead0=dead,
                stop_name=outside or stop_name(r["form"], s))


def retests(P, brk):
    """抜けた後、足全体が線+ATR×A36 の向こうに出てから線の近く(ATR×A37)へ戻り、向きの色で反発した足で入る。"""  # K43
    away, touch, back, turn = V.num("A36"), V.num("A37"), V.num("A38"), V.text("A39")
    lo, hi = V.nums("A16")
    rows = []
    for b in brk:
        s = b["s"]
        D, recs = P.D[s], P.recs[s]
        t0, ref, e5 = b["i"], b["ref_i"], b["end_i"]
        if V.on("A122") and not continued(D, t0):          # K28: 次の足が続かなかった抜けは、戻りの入りにも使わない
            continue
        start, end = s * b["wave_start"], s * b["wave_end"]
        line_form = b["form"] in ("SH", "HS")
        if line_form:
            si, bi, c1, c2 = (b["hs_n1"], b["hs_n2"], b["hs_p1"], b["hs_p2"]) if b["form"] == "HS" \
                else (b["s_i"], b["b_i"], b["c1_i"], b["c2_i"])
            line = lambda i: D.h[si] + (D.h[bi] - D.h[si]) / (bi - si) * (i - si)
            other = lambda i: D.l[c1] + (D.l[c2] - D.l[c1]) / (c2 - c1) * (i - c1)
            x1 = max(bi, c2)
            alive = lambda i: i - x1 <= x1 - si and line(i) > other(i)     # 形の長さより先へ伸ばさない
        else:
            alive = lambda i: True
            lv0 = D.h[b["a1"]]
            line = lambda i: lv0
        top = D.h[e5]
        inside, pending, n, first, peak = False, False, 0, -1, D.h[t0]
        left = False
        for u in range(t0 + 1, len(D.c)):
            lv, a = line(u), D.a[u]
            if not alive(u) or D.h[u] > top:
                break
            if V.on("A128") and V.on("A133"):          # 線の向こうへ戻ったのも、次の足が続いて初めて抜け
                j = u - 1
                if j > t0 and D.c[j] < line(j) - back * D.a[j] and continued(D, j, down=True):
                    break
            elif D.c[u] < lv - back * a:
                break
            if b["form"] == "SH" and V.on("A138") and D.c[u] < other(u) - V.num("A17") * a:     # 旗の反対側へ終値で出たら終わり
                break
            if b["form"] == "HS" and V.on("A137") and D.c[u] < D.l[ref]:                        # 右肩を終値で割ったら終わり
                break
            rec = recs.get(u)
            if rec is not None and (rec.i0, rec.e5) != (b["start_p"], e5):
                break
            if D.l[u] > lv + away * a:
                left, inside = True, False
            elif D.l[u] <= lv + touch * a:
                if not inside and left:
                    n += 1
                    inside, left = True, False
                    if not pending:
                        first, pending, before = u, True, peak
            else:
                inside = False
            peak = max(peak, D.h[u])
            if not pending:
                continue
            ok = D.c[u] > lv and D.c[u] > D.o[u] and D.c[u] > (D.c[u - 1] if turn == "close" else D.h[u - 1])
            if not ok:
                continue
            pending = False
            if rec is None or not (lo <= rec.ret <= hi):
                continue
            low = D.l[first:u + 1].min()
            wave = SimpleNamespace(i0=b["start_p"], s0=b["start_i"], e5=e5, low=b["low_i"], ret=b["retrace"], start=start, end=end)
            extra = {k: b[k] for k in ("shape", "s_i", "b_i", "c1_i", "c2_i", "hs_p1", "hs_n1", "hs_n2", "hs_p2") if k in b}
            row = make_row(P, s, u, wave, ref, lv, b["form"], low3_i=b["low3_i"], a1=b["a1"], etype="戻り", break_i=t0, ret_no=n,
                           depth_atr=round(float((before - low) / a), 2), brk_retrace=b["retrace"], brk_time=b["time"], **extra)
            if row:
                rows.append(row)
    return rows


def final_band():
    return V.num("A33"), V.num("A34")


def scan_times(P):
    """抜けを探す (向き, t)。押しの深さが帯の外の足は、あとで必ず落ちるので探さない。"""
    lo, hi = final_band()
    return [(s, t) for s in (1, -1) for t, r in sorted(P.recs[s].items()) if lo <= round(r.ret, 4) <= hi]


def generate(P, ts, part):
    """part = "line"(C3・C2・旗三角) か "hs"(三尊)。戻り値: (次の足の行, 戻りの行)。ts の順を保つ。"""
    first = V.text("A06")
    brk = (breaks if part == "line" else hs_breaks)(P, ts)
    brk = [r for r in brk if r["time"] >= first]
    for r in brk:
        r["brk_time"] = r["time"]
    nxt = [x for x in (next_bar(P, r) for r in brk) if x]
    ret = [x for x in retests(P, brk) if x["time"] >= first]
    return nxt, ret
