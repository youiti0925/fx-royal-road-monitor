"""時間足ごとの系列をまとめて持ち、時刻で対応させる。"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from fx_monitor.market.bars import BarArray, completed_upto, resample
from fx_monitor.market.symbol import symbol_meta
from fx_monitor.structure.waves import (
    C1_WAVE_PARAMS,
    WaveParams,
    WaveSeries,
    compute_waves,
    gap_flags,
    wilder_atr14,
)

WAVE_TFS: tuple[str, ...] = ("M5", "M15", "H1")
ALL_TFS: tuple[str, ...] = ("M5", "M15", "H1", "H4", "D1", "W1")


@dataclass(frozen=True)
class TFData:
    tf: str
    bars: BarArray
    gap: np.ndarray
    atr: np.ndarray  # 価格の単位。無効は NaN
    waves: WaveSeries | None  # WAVE_TFS だけ


@dataclass(frozen=True)
class BarStore:
    symbol: str
    pip: float
    tfs: dict[str, TFData]

    def asof_index(self, tf: str, asof_t: int) -> int | None:
        """asof_t までに完成した最後の足の index。なければ None。"""
        n = completed_upto(self.tfs[tf].bars, asof_t)
        return n - 1 if n > 0 else None


def build_store(
    m5: BarArray,
    h1: BarArray,
    *,
    symbol: str = "EURUSD",
    wave_params: WaveParams = C1_WAVE_PARAMS,
) -> BarStore:
    pip = symbol_meta(symbol).pip
    series = {
        "M5": m5,
        "M15": resample(m5, "M15"),
        "H1": h1,
        "H4": resample(h1, "H4"),
        "D1": resample(h1, "D1"),
        "W1": resample(h1, "W1"),
    }
    tfs: dict[str, TFData] = {}
    for tf in ALL_TFS:
        bars = series[tf]
        gap = gap_flags(bars)
        waves = compute_waves(bars, pip, wave_params) if tf in WAVE_TFS else None
        tfs[tf] = TFData(tf, bars, gap, wilder_atr14(bars, gap), waves)
    return BarStore(symbol, pip, tfs)


def truncate_inputs(m5: BarArray, h1: BarArray, i: int) -> tuple[BarArray, BarArray]:
    """M5 の足 i の終値時点で持っているはずのデータ (切り詰め不変テスト用)。"""
    return m5.slice(0, i + 1), h1.slice(0, completed_upto(h1, m5.t_close[i]))
