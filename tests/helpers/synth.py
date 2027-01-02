"""テスト用の合成足と手作りの足。"""

from __future__ import annotations

from typing import Mapping, Sequence

import numpy as np

from fx_monitor.market import clock
from fx_monitor.market.bars import TF_SECONDS, BarArray, check_bars, resample

_PIP = 1e-4
_START = 1_790_726_400  # 2026-09-30T00:00:00Z


def _closed(t: int) -> bool:
    """金曜 17:00 NY 〜 日曜 17:00 NY。"""
    d = clock.local_dt(t, clock.NY)
    wd = d.weekday()
    return (wd == 4 and d.hour >= 17) or wd == 5 or (wd == 6 and d.hour < 17)


def _bars(tf, t, o, h, l, c) -> BarArray:
    t = np.asarray(t, dtype=np.int64)
    bars = BarArray(
        tf,
        t,
        t + TF_SECONDS[tf],
        np.asarray(o, dtype=np.float64),
        np.asarray(h, dtype=np.float64),
        np.asarray(l, dtype=np.float64),
        np.asarray(c, dtype=np.float64),
        np.ones(len(t), dtype=np.int32),
    )
    check_bars(bars)
    return bars


def make_m5(
    n: int,
    seed: int,
    *,
    start_t: int = _START,
    sigma_pips: float = 2.0,
    tick_pips: float = 0.1,
    weekend_gaps: bool = True,
    p0: float = 1.1000,
) -> BarArray:
    rng = np.random.default_rng(seed)
    steps = rng.normal(0.0, sigma_pips / 2, size=(n, 4)) * _PIP
    path = p0 + np.cumsum(steps.ravel()).reshape(n, 4)
    opens = np.r_[p0, path[:-1, 3]]
    full = np.column_stack([opens, path])
    unit = tick_pips * _PIP

    def q(x):
        return np.round(x / unit) * unit

    times: list[int] = []
    t = start_t
    while len(times) < n:
        if not (weekend_gaps and _closed(t)):
            times.append(t)
        t += 300
    return _bars("M5", times, q(opens), q(full.max(axis=1)), q(full.min(axis=1)), q(path[:, 3]))


def make_h1_from_m5(m5: BarArray) -> BarArray:
    return resample(m5, "H1")


def bars_from_ohlc(
    rows: Sequence[tuple[float, float, float, float]],
    *,
    tf: str = "M5",
    start_t: int = _START,
    gaps_after: Mapping[int, int] | None = None,
) -> BarArray:
    gaps = dict(gaps_after or {})
    times: list[int] = []
    t = start_t
    for i in range(len(rows)):
        times.append(t)
        t += TF_SECONDS[tf] + gaps.get(i, 0)
    o, h, l, c = (list(col) for col in zip(*rows))
    return _bars(tf, times, o, h, l, c)


def flat_bars(closes: Sequence[float], **kw) -> BarArray:
    return bars_from_ohlc([(x, x, x, x) for x in closes], **kw)
