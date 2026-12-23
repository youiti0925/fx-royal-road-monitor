"""第 2 周のテスト用の補助。"""

from __future__ import annotations

from functools import lru_cache

from fx_monitor.market.bars import BarArray, resample
from fx_monitor.research.c2.profiles import P_H1, P_M5, build_context_c2, build_store_c2
from fx_monitor.research.context import ResearchContext
from tests.helpers.realdata import real_h1, small_real
from tests.helpers.synth import make_m5


def synth_h1(n: int, seed: int, sigma_pips: float = 9.0) -> BarArray:
    return resample(make_m5(n * 12, seed, sigma_pips=sigma_pips / 12**0.5), "H1")


@lru_cache(maxsize=None)
def small_h1_ctx() -> ResearchContext:
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 3000))
    return build_context_c2(P_H1, store)


@lru_cache(maxsize=None)
def small_m5_ctx_c2() -> ResearchContext:
    m5, h1 = small_real()
    return build_context_c2(P_M5, build_store_c2(P_M5, m5=m5, h1=h1))
