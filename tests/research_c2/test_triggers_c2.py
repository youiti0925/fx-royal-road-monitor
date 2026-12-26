"""プロファイル対応の水準トリガ (CYCLE2_PLAN 1.7)。"""

from functools import lru_cache

from fx_monitor.research.c2.profiles import P_H1, P_M5, build_context_c2, build_store_c2
from fx_monitor.research.c2.triggers_c2 import (
    LEVEL_KINDS,
    find_triggers_c2,
    level_triggers,
)
from fx_monitor.research.triggers import find_triggers
from tests.helpers.c2 import small_h1_ctx, small_m5_ctx_c2
from tests.helpers.realdata import real_h1


@lru_cache(maxsize=None)
def _h1_triggers():
    return level_triggers(small_h1_ctx(), P_H1, "H1")


def test_m5_equals_c1():
    ctx = small_m5_ctx_c2()
    mine = level_triggers(ctx, P_M5, "M5")
    assert mine and mine == find_triggers(ctx, "M5")


def test_h1_timeout_48_bars():
    out = _h1_triggers()
    assert out and all(t.timeout_t - t.t_close_k == 48 * 3600 for t in out)
    # 段階 2 で find_triggers_c2 は他の種類も返す。水準の行は同じで、全部の行が 48 本
    every = find_triggers_c2(small_h1_ctx(), P_H1, "H1")
    mine = [t for t in every if t.kind in LEVEL_KINDS]
    assert sorted(mine, key=lambda t: t.id) == sorted(out, key=lambda t: t.id)
    assert all(t.timeout_t - t.t_close_k == 48 * 3600 for t in every)


def test_h1_truncation_invariance():
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 2400))
    short = level_triggers(build_context_c2(P_H1, store), P_H1, "H1")

    def key(rows):
        return {(t.id, t.stop, t.attrs) for t in rows if t.k <= 2399}

    assert key(short) and key(short) == key(_h1_triggers())


def test_h1_no_sw_ltf():
    assert not [t for t in _h1_triggers() if t.family == "SW_LTF"]
