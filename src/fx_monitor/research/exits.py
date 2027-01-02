"""出口の一覧 (事前登録。計画 3.5)。これ以外を足さない。"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Literal


@dataclass(frozen=True)
class ExitSpec:
    exit_id: str
    stop_mode: Literal["TRIGGER", "PIPS", "ATR"]
    stop_val: float | None
    target_mode: Literal["RR", "PIPS", "ATR"]
    target_val: float
    time_bars: int | None
    status: Literal["COMPUTED", "STATIC_UNEVALUABLE"]
    note_ja: str


_ROW = "行ごとに、損切り幅か利確幅が 5 pips 未満なら評価不能"


def _rr(exit_id: str, rr: float, bars: int | None = None) -> ExitSpec:
    return ExitSpec(exit_id, "TRIGGER", None, "RR", rr, bars, "COMPUTED", _ROW)


def _pips(exit_id: str, target: float, stop: float, note: str,
          bars: int | None = None, status: str = "COMPUTED") -> ExitSpec:
    return ExitSpec(exit_id, "PIPS", stop, "PIPS", target, bars, status, note)


def _atr(exit_id: str, target: float, stop: float, bars: int | None = None) -> ExitSpec:
    return ExitSpec(exit_id, "ATR", stop, "ATR", target, bars, "COMPUTED", _ROW)


_STATIC = "5 pips 未満なので評価不能 (計算しない)"

EXITS: tuple[ExitSpec, ...] = (
    _rr("X_RR1", 1.0),
    _rr("X_RR2", 2.0),
    _pips("X_P5_5", 5.0, 5.0, "粗い (価格の約 4 刻み)。参考扱い"),
    _pips("X_P10_10", 10.0, 10.0, "主軸の出口"),
    _atr("X_A05_05", 0.5, 0.5),
    _atr("X_A10_10", 1.0, 1.0),
    _atr("X_A10_05", 1.0, 0.5),
    _atr("X_A20_10", 2.0, 1.0),
    _rr("X_RR1_T6", 1.0, 6),
    _rr("X_RR1_T12", 1.0, 12),
    _rr("X_RR1_T24", 1.0, 24),
    _atr("X_A10_10_T6", 1.0, 1.0, 6),
    _atr("X_A10_10_T12", 1.0, 1.0, 12),
    _atr("X_A10_10_T24", 1.0, 1.0, 24),
    _pips("X_P10_10_T12", 10.0, 10.0, "短い保有の比較用", 12),
    _pips("X_P10_10_T24", 10.0, 10.0, "短い保有の比較用", 24),
    _pips("X_P2_2", 2.0, 2.0, _STATIC, status="STATIC_UNEVALUABLE"),
    _pips("X_P3_3", 3.0, 3.0, _STATIC, status="STATIC_UNEVALUABLE"),
    _pips("X_P6_3", 6.0, 3.0, _STATIC, status="STATIC_UNEVALUABLE"),
)
PRIMARY_EXIT: str = "X_P10_10"
SIDE_EXITS: tuple[str, ...] = ("X_RR1", "X_P5_5")
SENS_EXITS: tuple[str, ...] = ("X_P10_10", "X_RR1", "X_P5_5")

_BY_ID = {e.exit_id: e for e in EXITS}


def exit_by_id(exit_id: str) -> ExitSpec:
    return _BY_ID[exit_id]


def exits_json() -> str:
    data = {"exits": [asdict(e) for e in EXITS], "primary_exit": PRIMARY_EXIT,
            "side_exits": list(SIDE_EXITS), "sens_exits": list(SENS_EXITS)}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
