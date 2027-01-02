"""実データの読み込み (テスト用。1 回だけ読む)。"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from fx_monitor.market.bars import BarArray, load_ohlc_csv
from fx_monitor.research.context import ResearchContext, build_context
from fx_monitor.structure.asof import build_store

_ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=None)
def real_m5() -> BarArray:
    return load_ohlc_csv(_ROOT / "data/ohlc/yf_eurusd_m5_60d_20261222.csv", "M5")


@lru_cache(maxsize=None)
def real_h1() -> BarArray:
    return load_ohlc_csv(_ROOT / "data/ohlc/yf_eurusd_h1_730d_20261222.csv", "H1")


@lru_cache(maxsize=None)
def small_real() -> tuple[BarArray, BarArray]:
    m5 = real_m5().slice(0, 4000)
    h1 = real_h1()
    start = int((h1.t < m5.t[0] - 150 * 86400).sum())
    return m5, h1.slice(start, len(h1))


@lru_cache(maxsize=None)
def small_ctx() -> ResearchContext:
    return build_context(build_store(*small_real()))
