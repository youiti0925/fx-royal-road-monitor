"""階層型 ATR ジグザグ (追補 2.1)。

全系列を左から 1 回だけ走る。ピボットは conf[level] の足で初めて使える。
読み出しは必ず wave_pivots_asof / last_confirmed_pivots / wave_legs_asof /
provisional_tip / wave_dow_state を通す (ws.pivots の conf には未来が入っている)。
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, replace
from typing import Literal

import numpy as np

from fx_monitor.market.bars import BarArray

WAVE_LEVELS: tuple[str, ...] = ("S", "M", "L")  # 段 0,1,2 = 小・中・大


@dataclass(frozen=True)
class WaveParams:
    ks: tuple[float, float, float] = (1.5, 3.0, 6.0)
    atr_period: int = 14
    atr_valid_from: int = 70
    tick_pips: float = 0.1  # データの価格刻み (pips)
    spread_floor_pips: float = 0.6
    use_floor: bool = True
    use_gap_rule: bool = True
    max_gap_s: int = 1800
    warmup_bars: int = 300
    same_bar_cand: Literal["EXTREME", "CLOSE"] = "CLOSE"
    # 同じ足で反転した直後の次の候補の価格。"EXTREME" は参照実装との一致テスト専用


LEGACY_7DAY_TICK_PIPS: float = 1.37

C1_TICK_PIPS: float = 1.2  # 実測の価格刻み (中央値 1.21 pips) [C1-04]
C1_WAVE_PARAMS = WaveParams(tick_pips=C1_TICK_PIPS)


@dataclass(frozen=True)
class WavePivot:
    i: int
    t: int
    price: float
    kind: Literal["H", "L"]
    conf: tuple[int | None, int | None, int | None]
    retest_count: int
    warmup: bool
    from_close: bool = False


@dataclass(frozen=True)
class WaveLeg:
    level: int
    i0: int
    p0: float
    i1: int
    p1: float
    up: bool
    confirmed_at: int
    spans_gap: bool
    impulse: bool | None
    len_atr: float
    bars: int
    n_sub: int | None


@dataclass(frozen=True)
class ProvisionalTip:
    level: int
    i: int
    price: float
    kind: Literal["H", "L"]
    provisional: bool = True


@dataclass(frozen=True)
class WaveSeries:
    tf: str
    params: WaveParams
    atr_w: np.ndarray
    thr: np.ndarray
    gap: np.ndarray
    pivots: tuple[WavePivot, ...]
    legs: tuple[tuple[WaveLeg, ...], tuple[WaveLeg, ...], tuple[WaveLeg, ...]]
    dir: np.ndarray
    tip_i: np.ndarray
    by_level: tuple[tuple[WavePivot, ...], tuple[WavePivot, ...], tuple[WavePivot, ...]]
    conf_by_level: tuple[np.ndarray, np.ndarray, np.ndarray]
    tip_price: np.ndarray


def gap_flags(bars: BarArray, max_gap_s: int = 1800) -> np.ndarray:
    n = len(bars)
    gap = np.zeros(n, dtype=bool)
    if n:
        gap[0] = True
        gap[1:] = bars.t[1:] - bars.t_close[:-1] > max_gap_s
    return gap


def wilder_atr14(
    bars: BarArray, gap: np.ndarray, period: int = 14, valid_from: int = 70
) -> np.ndarray:
    """ギャップ足の TR は h−l。出力は通し番号 r < valid_from の間 NaN (単位は価格)。"""
    h, l, c, g = bars.h.tolist(), bars.l.tolist(), bars.c.tolist(), gap.tolist()
    out = np.full(len(bars), np.nan)
    total = 0.0
    a = 0.0
    for t in range(len(bars)):
        r = t + 1
        if g[t] or t == 0:
            tr = h[t] - l[t]
        else:
            pc = c[t - 1]
            tr = max(h[t] - l[t], abs(h[t] - pc), abs(l[t] - pc))
        if r < period:
            total += tr
            continue
        if r == period:
            a = (total + tr) / period
        else:
            a = (a * (period - 1) + tr) / period
        if r >= valid_from:
            out[t] = a
    return out


class _Work:
    """処理中の作業用ピボット。"""

    __slots__ = ("idx", "price", "kind", "conf", "retest", "from_close")

    def __init__(self, idx: int, price: float, kind: str, retest: int, from_close: bool):
        self.idx = idx
        self.price = price
        self.kind = kind
        self.conf: list[int | None] = [None, None, None]
        self.retest = retest
        self.from_close = from_close


def _highest(evs: list[_Work]) -> _Work | None:
    return max(evs, key=lambda e: e.price) if evs else None  # 同値は最初


def _lowest(evs: list[_Work]) -> _Work | None:
    return min(evs, key=lambda e: e.price) if evs else None


def compute_waves(
    bars: BarArray,
    pip: float,
    params: WaveParams = WaveParams(),
    *,
    atr_override: np.ndarray | None = None,
) -> WaveSeries:
    """全系列を左から 1 回走る。atr_override はテスト専用 (しきい値の ATR を差し替える)。"""
    if (bars.n_src <= 0).any():
        raise ValueError("合成足 (n_src == 0) は第 1 周では扱いません")
    n = len(bars)
    gap = gap_flags(bars, params.max_gap_s)
    if not params.use_gap_rule:
        gap[1:] = False
    atr_w = wilder_atr14(bars, gap, params.atr_period, params.atr_valid_from)
    atr = atr_w if atr_override is None else np.asarray(atr_override, dtype=np.float64)
    if atr.shape != (n,):
        raise ValueError("atr_override の長さが足の本数と違います")
    floor = (2 * params.tick_pips + params.spread_floor_pips) * pip if params.use_floor else 0.0
    thr = np.stack([np.maximum(k * atr, floor) for k in params.ks]).reshape(3, n)

    dirs = np.zeros((3, n), dtype=np.int8)
    tip_i = np.full((3, n), -1, dtype=np.int32)
    tip_price = np.full((3, n), np.nan)
    works: dict[tuple[int, str], _Work] = {}
    order: list[list[_Work]] = [[], [], []]  # 段ごとの確定順

    valid = np.flatnonzero(~np.isnan(atr))
    t0 = int(valid[0]) if valid.size else n

    h, l, c = bars.h.tolist(), bars.l.tolist(), bars.c.tolist()
    ha, la = bars.h, bars.l
    th_l = [row.tolist() for row in thr]
    gap_l = gap.tolist()
    use_close = params.same_bar_cand == "CLOSE"

    d = [0, 0, 0]
    cand0: list | None = None  # 段 0 の候補 [idx, price, retest]
    hi_i = lo_i = t0
    cand: list[_Work | None] = [None, None, None]
    pool: list[list[_Work]] = [[], [], []]
    new_ev: list[list[_Work]] = [[], [], []]

    def settle(j: int, ev: _Work, t: int) -> None:
        ev.conf[j] = t
        new_ev[j].append(ev)
        order[j].append(ev)

    def settle0(t: int, idx: int, kind: str, price: float, retest: int) -> None:
        extreme = h[idx] if kind == "H" else l[idx]
        ev = _Work(idx, price, kind, retest, price != extreme)
        works[(idx, kind)] = ev
        settle(0, ev, t)

    for t in range(t0 + 1, n):
        ok = not gap_l[t]  # ギャップ足ではどの段も確定させない
        for evs in new_ev:
            evs.clear()

        # ---------- 段 0 ----------
        th = th_l[0][t]
        if d[0] == 0:
            if h[t] > h[hi_i]:
                hi_i = t
            if l[t] < l[lo_i]:
                lo_i = t
            if ok and hi_i != lo_i and h[hi_i] - l[lo_i] >= th:
                if hi_i < lo_i:
                    settle0(t, hi_i, "H", h[hi_i], 0)
                    d[0] = -1
                    cand0 = [lo_i, l[lo_i], 0]
                else:
                    settle0(t, lo_i, "L", l[lo_i], 0)
                    d[0] = 1
                    cand0 = [hi_i, h[hi_i], 0]
        elif d[0] == 1:
            if h[t] > cand0[1]:
                cand0 = [t, h[t], 0]
                if ok and h[t] - c[t] >= th:
                    settle0(t, t, "H", h[t], 0)
                    d[0] = -1
                    cand0 = [t, c[t] if use_close else l[t], 0]
            else:
                if h[t] == cand0[1]:
                    cand0[2] += 1
                if ok and cand0[1] - l[t] >= th:
                    idx = cand0[0]
                    settle0(t, idx, "H", cand0[1], cand0[2])
                    d[0] = -1
                    m = idx + 1 + int(np.argmin(la[idx + 1 : t + 1]))
                    cand0 = [m, l[m], 0]
        else:
            if l[t] < cand0[1]:
                cand0 = [t, l[t], 0]
                if ok and c[t] - l[t] >= th:
                    settle0(t, t, "L", l[t], 0)
                    d[0] = 1
                    cand0 = [t, c[t] if use_close else h[t], 0]
            else:
                if l[t] == cand0[1]:
                    cand0[2] += 1
                if ok and h[t] - cand0[1] >= th:
                    idx = cand0[0]
                    settle0(t, idx, "L", cand0[1], cand0[2])
                    d[0] = 1
                    m = idx + 1 + int(np.argmax(ha[idx + 1 : t + 1]))
                    cand0 = [m, h[m], 0]

        # ---------- 段 1, 2 ----------
        for j in (1, 2):
            th = th_l[j][t]
            for e in new_ev[j - 1]:
                pool[j].append(e)
                cj = cand[j]
                if d[j] == 1 and e.kind == "H" and (cj is None or e.price > cj.price):
                    cand[j] = e
                if d[j] == -1 and e.kind == "L" and (cj is None or e.price < cj.price):
                    cand[j] = e
            if d[j] == 0:
                hs = [e for e in pool[j] if e.kind == "H"]
                ls = [e for e in pool[j] if e.kind == "L"]
                if ok and hs and ls:
                    hi, lo = _highest(hs), _lowest(ls)
                    if hi.price - lo.price >= th:
                        first = hi if hi.idx < lo.idx else lo
                        settle(j, first, t)
                        d[j] = 1 if first.kind == "L" else -1
                        pool[j] = [e for e in pool[j] if e.idx > first.idx]
                        if d[j] == 1:
                            cand[j] = _highest([e for e in pool[j] if e.kind == "H"])
                        else:
                            cand[j] = _lowest([e for e in pool[j] if e.kind == "L"])
                continue
            cj = cand[j]
            if cj is None or not ok or t <= cj.idx:
                continue
            if d[j] == 1 and cj.price - la[cj.idx + 1 : t + 1].min() >= th:
                settle(j, cj, t)
                d[j] = -1
                pool[j] = [e for e in pool[j] if e.idx > cj.idx]
                cand[j] = _lowest([e for e in pool[j] if e.kind == "L"])
            elif d[j] == -1 and ha[cj.idx + 1 : t + 1].max() - cj.price >= th:
                settle(j, cj, t)
                d[j] = 1
                pool[j] = [e for e in pool[j] if e.idx > cj.idx]
                cand[j] = _highest([e for e in pool[j] if e.kind == "H"])

        # ---------- 足 t の記録 ----------
        dirs[0, t], dirs[1, t], dirs[2, t] = d
        if cand0 is not None:
            tip_i[0, t] = cand0[0]
            tip_price[0, t] = cand0[1]
        for j in (1, 2):
            if cand[j] is not None:
                tip_i[j, t] = cand[j].idx
                tip_price[j, t] = cand[j].price

    # ---------- 凍結 ----------
    times = bars.t.tolist()
    frozen: dict[tuple[int, str], WavePivot] = {}
    for key in sorted(works):  # (i, kind) 昇順。"H" が先
        w = works[key]
        frozen[key] = WavePivot(
            i=w.idx,
            t=int(times[w.idx]),
            price=float(w.price),
            kind=w.kind,
            conf=(w.conf[0], w.conf[1], w.conf[2]),
            retest_count=w.retest,
            warmup=w.conf[0] < t0 + params.warmup_bars,
            from_close=w.from_close,
        )
    by_level = tuple(tuple(frozen[(e.idx, e.kind)] for e in order[j]) for j in range(3))
    conf_by_level = tuple(
        np.array([p.conf[j] for p in by_level[j]], dtype=np.int64) for j in range(3)
    )
    pivots = tuple(frozen.values())
    legs = tuple(_build_legs(j, by_level, dirs, gap, atr_w) for j in range(3))
    return WaveSeries(
        tf=bars.tf,
        params=params,
        atr_w=atr_w,
        thr=thr,
        gap=gap,
        pivots=pivots,
        legs=legs,
        dir=dirs,
        tip_i=tip_i,
        by_level=by_level,
        conf_by_level=conf_by_level,
        tip_price=tip_price,
    )


def _build_legs(
    j: int,
    by_level: tuple[tuple[WavePivot, ...], ...],
    dirs: np.ndarray,
    gap: np.ndarray,
    atr_w: np.ndarray,
) -> tuple[WaveLeg, ...]:
    """脚 k は by_level[j][k] と by_level[j][k+1] を結ぶ。値は確定の足の時点の情報だけで決まる。"""
    sub_i = sorted(p.i for p in by_level[j - 1]) if j > 0 else []
    gaps_cum = np.cumsum(gap)
    out: list[WaveLeg] = []
    for prev, p in zip(by_level[j], by_level[j][1:]):
        s = p.conf[j]
        up = p.price > prev.price
        longer = None
        if out:
            longer = abs(p.price - prev.price) > abs(out[-1].p1 - out[-1].p0)
        same = None
        if j < 2 and dirs[j + 1, s] != 0:
            same = bool(dirs[j + 1, s] == 1) == up
        if same is True or longer is True:
            impulse = True
        elif same is None and longer is None:
            impulse = None
        else:
            impulse = False
        out.append(
            WaveLeg(
                level=j,
                i0=prev.i,
                p0=prev.price,
                i1=p.i,
                p1=p.price,
                up=up,
                confirmed_at=s,
                spans_gap=bool(gaps_cum[p.i] - gaps_cum[prev.i] > 0),
                impulse=impulse,
                len_atr=float(abs(p.price - prev.price) / atr_w[s]) if atr_w[s] > 0 else math.nan,
                bars=p.i - prev.i,
                # i0 == i1 (同じ足の脚) では 0
                n_sub=None
                if j == 0
                else max(0, bisect_left(sub_i, p.i) - bisect_right(sub_i, prev.i)),
            )
        )
    return tuple(out)


def _mask(p: WavePivot, asof_i: int) -> WavePivot:
    """asof_i より後の conf を隠した写し (隠す物がなければ同じ不変オブジェクト)。"""
    if all(x is None or x <= asof_i for x in p.conf):
        return p
    return replace(p, conf=tuple(x if (x is not None and x <= asof_i) else None for x in p.conf))


def _n_confirmed(ws: WaveSeries, asof_i: int, level: int) -> int:
    return int(np.searchsorted(ws.conf_by_level[level], asof_i, side="right"))


def wave_pivots_asof(ws: WaveSeries, asof_i: int, level: int, lo_i: int = 0) -> list[WavePivot]:
    n = _n_confirmed(ws, asof_i, level)
    out = [_mask(p, asof_i) for p in ws.by_level[level][:n] if p.i >= lo_i]
    out.sort(key=lambda p: (p.i, p.kind))
    return out


def last_confirmed_pivots(
    ws: WaveSeries,
    asof_i: int,
    level: int,
    kind: Literal["H", "L"],
    n: int,
    *,
    skip_warmup: bool = True,
) -> list[WavePivot]:
    """確定が新しい順に最大 n 個。"""
    out: list[WavePivot] = []
    seq = ws.by_level[level]
    for k in range(_n_confirmed(ws, asof_i, level) - 1, -1, -1):
        if len(out) >= n:
            break
        p = seq[k]
        if p.kind != kind or (skip_warmup and p.warmup):
            continue
        out.append(_mask(p, asof_i))
    return out


def wave_legs_asof(ws: WaveSeries, asof_i: int, level: int) -> list[WaveLeg]:
    legs = ws.legs[level]
    n = bisect_right(legs, asof_i, key=lambda g: g.confirmed_at)
    return list(legs[:n])


def provisional_tip(ws: WaveSeries, asof_i: int, level: int) -> ProvisionalTip | None:
    d = int(ws.dir[level, asof_i])
    i = int(ws.tip_i[level, asof_i])
    if d == 0 or i < 0:
        return None
    return ProvisionalTip(
        level=level, i=i, price=float(ws.tip_price[level, asof_i]), kind="H" if d == 1 else "L"
    )


def last_impulse_leg(ws: WaveSeries, asof_i: int, level: int) -> WaveLeg | None:
    legs = wave_legs_asof(ws, asof_i, level)
    pivots = ws.by_level[level]
    for k in range(len(legs) - 1, -1, -1):
        if legs[k].impulse is True and not (pivots[k].warmup or pivots[k + 1].warmup):
            return legs[k]
    return None


def wave_dow_state(
    ws: WaveSeries, bars: BarArray, asof_i: int, level: int
) -> tuple[Literal["UP", "DOWN", "MIXED", "UNKNOWN"], bool]:
    hs = last_confirmed_pivots(ws, asof_i, level, "H", 2)
    ls = last_confirmed_pivots(ws, asof_i, level, "L", 2)
    a = float(ws.atr_w[asof_i])
    if len(hs) < 2 or len(ls) < 2 or math.isnan(a):
        return "UNKNOWN", False
    h1, h2 = sorted(hs, key=lambda p: p.i)
    l1, l2 = sorted(ls, key=lambda p: p.i)
    band = 0.25 * a
    if h2.price - h1.price > band and l2.price - l1.price > band:
        state = "UP"
    elif h1.price - h2.price > band and l1.price - l2.price > band:
        state = "DOWN"
    else:
        state = "MIXED"
    close = float(bars.c[asof_i])
    broken = (state == "UP" and close < l2.price - band) or (
        state == "DOWN" and close > h2.price + band
    )
    return state, broken


def _js(v) -> str:
    """キー順を保った JSON 断片。浮動小数は %.10g、有限でない値は null。"""
    if v is None:
        return "null"
    if isinstance(v, (bool, np.bool_)):
        return "true" if v else "false"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        return "%.10g" % v if math.isfinite(v) else "null"
    if isinstance(v, str):
        return '"' + v + '"'
    if isinstance(v, dict):
        return "{" + ",".join(f'"{k}":{_js(x)}' for k, x in v.items()) + "}"
    return "[" + ",".join(_js(x) for x in v) + "]"


_PIVOT_KEYS = ("i", "t", "price", "kind", "conf", "retest_count", "warmup", "from_close")
_LEG_KEYS = (
    "level",
    "i0",
    "p0",
    "i1",
    "p1",
    "up",
    "confirmed_at",
    "spans_gap",
    "impulse",
    "len_atr",
    "bars",
    "n_sub",
)
_TIP_KEYS = ("level", "i", "price", "kind", "provisional")


def wave_json(ws: WaveSeries, asof_i: int) -> str:
    levels = []
    for j in range(3):
        tip = provisional_tip(ws, asof_i, j)
        levels.append(
            {
                "pivots": [
                    {k: getattr(p, k) for k in _PIVOT_KEYS}
                    for p in wave_pivots_asof(ws, asof_i, j)
                ],
                "legs": [
                    {k: getattr(g, k) for k in _LEG_KEYS} for g in wave_legs_asof(ws, asof_i, j)
                ],
                "tip": None if tip is None else {k: getattr(tip, k) for k in _TIP_KEYS},
            }
        )
    return _js(
        {"levels": levels, "dir": ws.dir[:, asof_i].tolist(), "tip_i": ws.tip_i[:, asof_i].tolist()}
    )
