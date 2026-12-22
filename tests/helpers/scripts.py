"""段階 3 のテスト用の台本。"""

from __future__ import annotations

from datetime import datetime

import numpy as np

from fx_monitor.market.bars import BarArray
from fx_monitor.research.level_objects import LevelObject, ObjEvent, new_object, step_object
from fx_monitor.research.triggers import Trigger
from fx_monitor.structure.level_sets import Level
from tests.helpers.synth import bars_from_ohlc

PIP = 1e-4


def const_atr(n: int, pips: float = 10.0) -> np.ndarray:
    return np.full(n, pips * PIP)


def _object(price: float, atr_pips: float, c_k: float) -> LevelObject:
    level = Level(price, "round_00", "ROUND", "REAL", 0, 0, "ROUND")
    return new_object(level, 0, 0, c_k, atr_pips * PIP, PIP)


def sup_object(price: float = 1.1000, atr_pips: float = 10.0) -> LevelObject:
    return _object(price, atr_pips, price + 0.0020)


def res_object(price: float = 1.1000, atr_pips: float = 10.0) -> LevelObject:
    return _object(price, atr_pips, price - 0.0020)


def run_script(obj: LevelObject, rows, atr_pips: float = 10.0) -> list[list[ObjEvent]]:
    """rows[0] は生成の足。返り値の index は足の index。"""
    o, h, l, c = (list(col) for col in zip(*rows))
    atr = const_atr(len(rows), atr_pips)
    return [step_object(obj, o, h, l, c, atr, k, PIP) for k in range(len(rows))]


def m5_for_sim(rows, start: str = "2026-11-04T12:00:00Z") -> BarArray:
    t = int(datetime.fromisoformat(start.replace("Z", "+00:00")).timestamp())
    return bars_from_ohlc(rows, start_t=t)


def make_trigger(**kw) -> Trigger:
    t_close = kw.get("t_close_k", 1_793_793_900)  # 2026-11-04T12:05:00Z
    base = dict(id="X", kind="B1_TOUCH", tf="M5", k=0, t_close_k=t_close, side="LONG",
                source="REAL", object_id="obj", family="ROUND", level_type="round_00",
                origin="ROUND", level_price=1.1000, stop=1.09908, atr_pips=10.0,
                timeout_t=t_close + 96 * 300, dup_of=None, attrs=())
    base.update(kw)
    return Trigger(**base)
