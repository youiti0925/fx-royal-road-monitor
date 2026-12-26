"""期間の分割 (計画 4.2)。境界は固定値。結果を見てから変えない。"""

from __future__ import annotations

import json
from typing import Literal

from fx_monitor.market import clock
from fx_monitor.market.bars import BarArray, completed_upto

T_DISCOVERY_START: int = 1791147600  # 2026-10-04T21:00:00Z = NY 日曜 17:00 (EDT)
T_VALIDATION_START: int = 1795989600  # 2026-11-29T22:00:00Z = NY 日曜 17:00 (EST)
T_DATA_END: int = 1797954300 + 300  # 最後の M5 足の終値 2026-12-22T15:50:00Z

SplitName = Literal["WARMUP", "DISCOVERY", "VALIDATION"]
# 週あたりの回数の分母 (取引週の数。検証は 3 週と 2 日)
WEEKS_IN_SPLIT: dict[str, float] = {"DISCOVERY": 8.0, "VALIDATION": 3.4}


def split_of(t_close_k: int) -> SplitName:
    if t_close_k < T_DISCOVERY_START:
        return "WARMUP"
    if t_close_k < T_VALIDATION_START:
        return "DISCOVERY"
    return "VALIDATION"


def week_id(t_utc: int) -> int:
    return clock.trading_week_start(t_utc)


def day_id(t_utc: int) -> int:
    return clock.d1_bucket(t_utc)[0]


def truncate_for_discovery(m5: BarArray, h1: BarArray) -> tuple[BarArray, BarArray]:
    """t_close <= 検証の開始 の足だけ (index 0 から)。"""
    return (m5.slice(0, completed_upto(m5, T_VALIDATION_START)),
            h1.slice(0, completed_upto(h1, T_VALIDATION_START)))


def splits_json() -> str:
    data = {"discovery_start": T_DISCOVERY_START, "validation_start": T_VALIDATION_START,
            "data_end": T_DATA_END, "weeks_in_split": WEEKS_IN_SPLIT,
            "rule_ja": "トリガ足の終値の時刻で分ける。開始を含み、次の開始を含まない"}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
