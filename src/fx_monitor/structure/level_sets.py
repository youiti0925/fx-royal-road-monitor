"""水平の水準と、その対のプラセボ (追補 2.3.1、計画 2.5)。

levels_asof は毎回その足の終値時刻で分かる情報だけから作り直す。
プラセボの乱数は placebo_rng のキーだけで決まる (データの長さや呼び出し順に依存しない)。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Literal

import numpy as np

from fx_monitor.market import clock
from fx_monitor.structure.asof import BarStore
from fx_monitor.structure.floor_pivots import floor_pivot_levels
from fx_monitor.structure.waves import last_confirmed_pivots, last_impulse_leg

LevelFamily = Literal["ROUND", "PDHL", "PWHL", "PP_TRAD", "PP_FIB", "PP_CAM", "FIBR", "FIBE",
                      "SW_LTF", "SW_HTF"]
FAMILIES: tuple[str, ...] = ("ROUND", "PDHL", "PWHL", "PP_TRAD", "PP_FIB", "PP_CAM", "FIBR",
                             "FIBE", "SW_LTF", "SW_HTF")
ORIGIN: dict[str, str] = {"ROUND": "ROUND", "PDHL": "DAY", "PP_TRAD": "DAY", "PP_FIB": "DAY",
                          "PP_CAM": "DAY", "PWHL": "WEEK", "FIBR": "WAVE", "FIBE": "WAVE",
                          "SW_LTF": "SWING_LTF", "SW_HTF": "SWING_HTF"}
PP_FIB_DUP: dict[str, str] = {"pp_fib_R3": "pp_trad_R2", "pp_fib_S3": "pp_trad_S2"}
PLACEBO_SEED: int = 20261222
LEVEL_TAU: float = 0.25
FIB_PLACEBO_MAX_DRAWS: int = 200
FIBR_RATIOS = (0.236, 0.382, 0.5, 0.618, 0.786)
FIBE_RATIOS = (1.272, 1.618, 2.0, 2.618)
ROUND_SPAN_PIPS: int = 150
N_SWING_M: int = 3
N_SWING_L: int = 2
SWING_TF: dict[str, str] = {"SW_LTF": "M5", "SW_HTF": "H1"}

_FIBR_TYPES = ("fibr_236", "fibr_382", "fibr_500", "fibr_618", "fibr_786")
_FIBE_TYPES = ("fibe_1272", "fibe_1618", "fibe_2000", "fibe_2618")
_PP_PREFIX = {"PP_TRAD": "pp_trad_", "PP_FIB": "pp_fib_", "PP_CAM": "pp_cam_"}


@dataclass(frozen=True)
class Level:
    price: float
    level_type: str
    family: str
    source: Literal["REAL", "PLACEBO"]
    rep: int
    valid_from_t: int
    anchor_key: str


@dataclass(frozen=True)
class LevelSet:
    levels: tuple[Level, ...]
    fibr_separable: int | None
    fibe_separable: int | None


def placebo_rng(family: str, anchor_key: str, rep: int) -> np.random.Generator:
    digest = hashlib.sha256(f"{PLACEBO_SEED}|{family}|{anchor_key}|{rep}".encode()).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "big"))


def level_key(lv: Level) -> str:
    return (f"{lv.source[0]}{lv.rep}|{lv.family}|{lv.level_type}|{lv.anchor_key}"
            f"|{lv.price:.5f}")


def _fib_price(p0: float, p1: float, ratio: float, extension: bool) -> float:
    """脚 p0 -> p1 の比率 ratio の価格。戻し (extension=False) と拡張。"""
    up = p1 > p0
    lo, hi = (p0, p1) if up else (p1, p0)
    r = hi - lo
    if extension:
        return lo + ratio * r if up else hi - ratio * r
    return hi - ratio * r if up else lo + ratio * r


def fib_prices(p0: float, p1: float) -> dict[str, float]:
    out = {t: _fib_price(p0, p1, x, False) for t, x in zip(_FIBR_TYPES, FIBR_RATIOS)}
    out.update({t: _fib_price(p0, p1, x, True) for t, x in zip(_FIBE_TYPES, FIBE_RATIOS)})
    return out


def _pair(family: str, types_prices, rep: int, valid_from: int, anchor: str,
          shift: float) -> list[Level]:
    out: list[Level] = []
    for level_type, price in types_prices:
        out.append(Level(float(price), level_type, family, "REAL", 0, valid_from, anchor))
        out.append(Level(float(price) + shift, "pb_" + level_type, family, "PLACEBO", rep,
                         valid_from, anchor))
    return out


def _round_levels(c: float, pip: float, asof_t: int, rep: int) -> list[Level]:
    p = round(c / pip)
    w0 = clock.trading_week_start(asof_t)
    off = float(placebo_rng("ROUND", str(w0), rep).uniform(8.0, 42.0))
    out: list[Level] = []
    first = (p - ROUND_SPAN_PIPS) // 50 * 50 - 50
    for g in range(first, p + ROUND_SPAN_PIPS + 51, 50):
        name = "round_00" if g % 100 == 0 else "round_50"
        if abs(g - p) <= ROUND_SPAN_PIPS:
            out.append(Level(round(g * pip, 5), name, "ROUND", "REAL", 0, 0, "ROUND"))
        if abs(g + off - p) <= ROUND_SPAN_PIPS:
            out.append(Level((g + off) * pip, "pb_" + name, "ROUND", "PLACEBO", rep, w0,
                             str(w0)))
    return out


def _period_shift(family: str, anchor: str, rep: int, span: float) -> float:
    rng = placebo_rng(family, anchor, rep)
    u = float(rng.uniform(0.15, 1.0))
    s = int(rng.choice([-1, 1]))
    return s * u * span


def _day_week_levels(store: BarStore, asof_t: int, rep: int) -> list[Level]:
    out: list[Level] = []
    d = store.asof_index("D1", asof_t)
    if d is not None:
        bars = store.tfs["D1"].bars
        h, l, c = float(bars.h[d]), float(bars.l[d]), float(bars.c[d])
        anchor = str(int(bars.t[d]))
        valid = int(bars.t_close[d])
        shift = _period_shift("DAY", anchor, rep, h - l)
        out += _pair("PDHL", (("prev_day_high", h), ("prev_day_low", l)), rep, valid, anchor,
                     shift)
        pp = floor_pivot_levels(h, l, c)
        for family, prefix in _PP_PREFIX.items():
            items = [(k, v) for k, v in pp.items() if k.startswith(prefix) and k not in PP_FIB_DUP]
            out += _pair(family, items, rep, valid, anchor, shift)
    w = store.asof_index("W1", asof_t)
    if w is not None:
        bars = store.tfs["W1"].bars
        h, l = float(bars.h[w]), float(bars.l[w])
        anchor = str(int(bars.t[w]))
        shift = _period_shift("WEEK", anchor, rep, h - l)
        out += _pair("PWHL", (("prev_week_high", h), ("prev_week_low", l)), rep,
                     int(bars.t_close[w]), anchor, shift)
    return out


def _swing_levels(store: BarStore, asof_t: int, rep: int) -> list[Level]:
    out: list[Level] = []
    for family, tf in SWING_TF.items():
        data = store.tfs[tf]
        ws = data.waves
        j = store.asof_index(tf, asof_t)
        if ws is None or j is None:
            continue
        bars = data.bars
        for kind in ("H", "L"):
            seen: dict[int, object] = {}
            for level, n in ((1, N_SWING_M), (2, N_SWING_L)):
                for p in last_confirmed_pivots(ws, j, level, kind, n):
                    seen.setdefault(p.i, p)
            for i in sorted(seen):
                p = seen[i]
                conf_m = p.conf[1]
                size = "l" if p.conf[2] is not None else "m"
                name = f"sw_{tf.lower()}_{size}_{'high' if kind == 'H' else 'low'}"
                anchor = f"{tf}:{int(bars.t[p.i])}:{p.kind}"
                rng = placebo_rng("SWING", anchor, rep)
                u = float(rng.uniform(0.5, 1.5))
                s = int(rng.choice([-1, 1]))
                shift = s * u * float(ws.thr[1][conf_m])
                out += _pair(family, ((name, p.price),), rep, int(bars.t_close[conf_m]), anchor,
                             shift)
    return out


def _fib_family(family: str, leg, valid_from: int, anchor: str, atr_conf: float,
                rep: int) -> list[Level] | None:
    """本物とプラセボの組。分離できるプラセボがそろわなければ None。"""
    extension = family == "FIBE"
    types = _FIBE_TYPES if extension else _FIBR_TYPES
    ratios = FIBE_RATIOS if extension else FIBR_RATIOS
    lo_r, hi_r = (1.10, 2.80) if extension else (0.15, 0.90)
    span = abs(leg.p1 - leg.p0)
    min_dist = 2 * LEVEL_TAU * atr_conf
    if not (span > 0 and min_dist >= 0):  # NaN もここで落ちる
        return None
    rng = placebo_rng(family, anchor, rep)
    picked: list[float] = []
    for _ in range(FIB_PLACEBO_MAX_DRAWS):
        x = float(rng.uniform(lo_r, hi_r))
        if all(abs(x - r) * span >= min_dist for r in ratios):
            picked.append(x)
            if len(picked) == len(ratios):
                break
    if len(picked) < len(ratios):
        return None
    out = [Level(_fib_price(leg.p0, leg.p1, r, extension), t, family, "REAL", 0, valid_from,
                 anchor) for t, r in zip(types, ratios)]
    out += [Level(_fib_price(leg.p0, leg.p1, x, extension), f"pb_{family.lower()}_{n}", family,
                  "PLACEBO", rep, valid_from, anchor) for n, x in enumerate(sorted(picked))]
    return out


def levels_asof(store: BarStore, tf: str, k: int, *, rep: int = 0) -> LevelSet:
    data = store.tfs[tf]
    bars = data.bars
    asof_t = int(bars.t_close[k])
    c = float(bars.c[k])
    levels = _round_levels(c, store.pip, asof_t, rep)
    levels += _day_week_levels(store, asof_t, rep)
    levels += _swing_levels(store, asof_t, rep)

    separable: dict[str, int | None] = {"FIBR": None, "FIBE": None}
    leg = None if data.waves is None else last_impulse_leg(data.waves, k, 1)
    if leg is not None:
        anchor = f"{tf}:{int(bars.t[leg.i0])}:{int(bars.t[leg.i1])}"
        valid = int(bars.t_close[leg.confirmed_at])
        atr_conf = float(data.atr[leg.confirmed_at])
        for family in ("FIBR", "FIBE"):
            made = _fib_family(family, leg, valid, anchor, atr_conf, rep)
            separable[family] = 0 if made is None else 1
            levels += made or []

    rank = {f: n for n, f in enumerate(FAMILIES)}
    levels.sort(key=lambda lv: (lv.source != "REAL", rank[lv.family], lv.level_type, lv.price))
    return LevelSet(tuple(levels), separable["FIBR"], separable["FIBE"])
