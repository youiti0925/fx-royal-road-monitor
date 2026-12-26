"""プロファイル別の出口 (事前登録。CYCLE2_PLAN 0B.3)。これ以外を足さない。"""

from __future__ import annotations

import json
from dataclasses import asdict

from fx_monitor.research import exits as c1
from fx_monitor.research.c2.profiles import PROFILES
from fx_monitor.research.exits import ExitSpec

# time_bars は H1 の本数。simulate はトリガの期限 (48 本) との早い方を使う
_NOTE = "期限はトリガの期限 (48 本) との早い方"


def _h1(exit_id: str, mode: str, stop: float | None, target_mode: str, target: float,
        bars: int | None, note: str) -> ExitSpec:
    return ExitSpec(exit_id, mode, stop, target_mode, target, bars, "COMPUTED", note)


EXITS_M5: tuple[ExitSpec, ...] = c1.EXITS
EXITS_H1: tuple[ExitSpec, ...] = (
    _h1("X_H20_20", "PIPS", 20.0, "PIPS", 20.0, 48, "主軸の出口 (固定 20/20)"),
    _h1("X_H30_30", "PIPS", 30.0, "PIPS", 30.0, 72, "固定 30/30。" + _NOTE),
    _h1("X_HA10_10", "ATR", 1.0, "ATR", 1.0, 48, "ATR 倍率"),
    _h1("X_HA15_15", "ATR", 1.5, "ATR", 1.5, 48, "ATR 倍率"),
    _h1("X_HA10_20", "ATR", 1.0, "ATR", 2.0, 72, "ATR 倍率 (非対称)。" + _NOTE),
    _h1("X_HA20_30", "ATR", 2.0, "ATR", 3.0, 48, "旧アプリの出口"),
    _h1("X_HRR1", "TRIGGER", None, "RR", 1.0, None, "トリガの構造の損切り"),
    _h1("X_HRR2", "TRIGGER", None, "RR", 2.0, None, "トリガの構造の損切り"),
    _h1("X_HTIME24", "ATR", 3.0, "ATR", 3.0, 24, "時間切れが主な出口 (24 本)"),
)
SENS_EXITS: dict[str, tuple[str, ...]] = {"P_M5": c1.SENS_EXITS,
                                          "P_H1": ("X_H20_20", "X_HRR1")}
_BY_PROFILE: dict[str, tuple[ExitSpec, ...]] = {"P_M5": EXITS_M5, "P_H1": EXITS_H1}


def exits_for(profile_id: str) -> tuple[ExitSpec, ...]:
    return _BY_PROFILE[profile_id]


def exit_by_id_c2(profile_id: str, exit_id: str) -> ExitSpec:
    for spec in exits_for(profile_id):
        if spec.exit_id == exit_id:
            return spec
    raise KeyError(exit_id)


def exits_json() -> str:
    data = {pid: {"exits": [asdict(e) for e in specs],
                  "primary_exit": PROFILES[pid].primary_exit,
                  "sens_exits": list(SENS_EXITS[pid])}
            for pid, specs in _BY_PROFILE.items()}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
