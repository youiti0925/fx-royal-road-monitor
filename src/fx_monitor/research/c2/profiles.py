"""研究の設定 P_M5 / P_H1、区分、区間のブロック、ストアと文脈 (CYCLE2_PLAN 0B・1.4)。

区分の境界は固定値。結果を見てから変えない。LOCKBOX を読む経路は作らない。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Mapping

import numpy as np

from fx_monitor.market import clock
from fx_monitor.market.bars import BarArray, completed_upto, resample
from fx_monitor.market.event_coverage import EMPTY_CALENDAR, CoveredCalendar, legacy_calendar
from fx_monitor.market.symbol import symbol_meta
from fx_monitor.research import splits
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.costs import COST_AUTO, CostModel
from fx_monitor.structure.asof import BarStore, TFData, build_store
from fx_monitor.structure.indicators_series import compute_indicators
from fx_monitor.structure.waves import C1_WAVE_PARAMS, compute_waves, gap_flags, wilder_atr14


@dataclass(frozen=True)
class Profile:
    profile_id: str  # "P_M5" | "P_H1"
    prereg_id: str
    base_tf: str
    trigger_tfs: tuple[str, ...]
    htf_tfs: tuple[str, str, str]
    wave_tfs: tuple[str, ...]
    ind_tfs: tuple[str, ...]
    timeout_bars: Mapping[str, int]
    primary_exit: str
    block_a: str  # "week" | "month"
    block_b: str  # "day" | "week"
    baseline_max_days: int
    baseline_exits: tuple[str, ...]
    t_discovery_start: int
    t_validation_start: int
    t_lockbox_start: int | None
    t_data_end: int


P_M5 = Profile(
    profile_id="P_M5", prereg_id="c2-p_m5", base_tf="M5", trigger_tfs=("M5", "M15"),
    htf_tfs=("H1", "H4", "D1"), wave_tfs=("M5", "M15", "H1"),
    ind_tfs=("M5", "M15", "H1", "H4", "D1"), timeout_bars={"M5": 96, "M15": 48},
    primary_exit="X_P10_10", block_a="week", block_b="day", baseline_max_days=28,
    baseline_exits=("X_P10_10",),
    t_discovery_start=1791147600,  # 2026-10-04T21:00Z
    t_validation_start=1795989600,  # 2026-11-29T22:00Z
    t_lockbox_start=None,
    t_data_end=1797954600,  # 2026-12-22T15:50Z
)

P_H1 = Profile(
    profile_id="P_H1", prereg_id="c2-p_h1", base_tf="H1", trigger_tfs=("H1",),
    htf_tfs=("H4", "D1", "W1"), wave_tfs=("H1", "H4", "D1"),
    ind_tfs=("H1", "H4", "D1", "W1"), timeout_bars={"H1": 48},
    primary_exit="X_H20_20", block_a="month", block_b="week", baseline_max_days=90,
    baseline_exits=("X_H20_20", "X_HA10_10"),
    t_discovery_start=1725224400,  # 2024-09-01T21:00Z
    t_validation_start=1768773600,  # 2026-01-18T22:00Z
    t_lockbox_start=1783285200,  # 2026-07-05T21:00Z
    t_data_end=1797955200,  # 2026-12-22T16:00Z
)

PROFILES: dict[str, Profile] = {"P_M5": P_M5, "P_H1": P_H1}

SWAP_SENS_PIPS_PER_NIGHT: float = 0.5


def split_of(profile: Profile, t_close_k: int) -> str:
    if t_close_k < profile.t_discovery_start:
        return "WARMUP"
    if t_close_k < profile.t_validation_start:
        return "DISCOVERY"
    if profile.t_lockbox_start is None:
        return "VALIDATION" if t_close_k < profile.t_data_end + 1 else "AFTER"
    if t_close_k < profile.t_lockbox_start:
        return "VALIDATION"
    return "LOCKBOX" if t_close_k <= profile.t_data_end else "AFTER"


def month_id(t: int) -> int:
    d = clock.local_dt(t, clock.NY)
    return d.year * 100 + d.month


def block_id(scheme: str, t: int) -> int:
    fn = {"week": splits.week_id, "day": splits.day_id, "month": month_id}.get(scheme)
    if fn is None:
        raise ValueError(f"ブロックの指定が違います: {scheme!r}")
    return fn(t)


def nights_held(entry_t: int, exit_t: int) -> int:
    """(entry_t, exit_t] にある NY 17:00 の回数。"""
    t = clock.next_ny_17(clock.trading_day_start(entry_t))
    n = 0
    while t <= exit_t:
        n += 1
        t = clock.next_ny_17(t)
    return n


def truncate_for_split(profile: Profile, split: str, bars: BarArray) -> BarArray:
    """区分より後の足を読ませない。"""
    if split == "DISCOVERY":
        return bars.slice(0, completed_upto(bars, profile.t_validation_start))
    if split == "VALIDATION":
        if profile.t_lockbox_start is None:
            return bars
        return bars.slice(0, completed_upto(bars, profile.t_lockbox_start))
    raise ValueError("この区分は第 2 周では作れません")


def _empty_bars(tf: str) -> BarArray:
    ints = [np.zeros(0, dtype=np.int64) for _ in range(2)]
    prices = [np.zeros(0, dtype=np.float64) for _ in range(4)]
    return BarArray(tf, *ints, *prices, np.zeros(0, dtype=np.int32))


def build_store_c2(profile: Profile, *, m5: BarArray | None, h1: BarArray,
                   symbol: str = "EURUSD") -> BarStore:
    if profile.base_tf == "M5":
        if m5 is None:
            raise ValueError("この設定には M5 の足が要ります")
        return build_store(m5, h1, symbol=symbol)
    pip = symbol_meta(symbol).pip
    series = {"H1": h1, "H4": resample(h1, "H4"), "D1": resample(h1, "D1"),
              "W1": resample(h1, "W1"), "M5": _empty_bars("M5"), "M15": _empty_bars("M15")}
    tfs: dict[str, TFData] = {}
    for tf, bars in series.items():
        if len(bars):
            gap = gap_flags(bars)
            atr = wilder_atr14(bars, gap)
        else:
            gap, atr = np.zeros(0, dtype=bool), np.zeros(0)
        waves = (compute_waves(bars, pip, C1_WAVE_PARAMS)
                 if tf in profile.wave_tfs and len(bars) else None)
        tfs[tf] = TFData(tf, bars, gap, atr, waves)
    return BarStore(symbol, pip, tfs)


def build_context_c2(profile: Profile, store: BarStore, *,
                     calendar: CoveredCalendar = EMPTY_CALENDAR,
                     cost: CostModel = COST_AUTO) -> ResearchContext:
    ind = {tf: compute_indicators(store.tfs[tf].bars, store.tfs[tf].gap) for tf in profile.ind_tfs}
    ctx = ResearchContext(store, store.pip, ind, legacy_calendar(calendar), cost, {})
    ctx.cache[("c2", "calendar")] = calendar
    ctx.cache[("c2", "profile")] = profile
    return ctx


def profiles_json() -> str:
    data = {"profiles": {k: asdict(v) for k, v in PROFILES.items()},
            "swap_sens_pips_per_night": SWAP_SENS_PIPS_PER_NIGHT,
            "split_rule_ja": "トリガ足の終値の時刻で分ける。開始を含み、次の開始を含まない。"
                             "LOCKBOX は第 2 周では開けない"}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
