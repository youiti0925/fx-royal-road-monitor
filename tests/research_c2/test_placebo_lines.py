"""斜め線のプラセボ (CYCLE2_PLAN 2.3)。"""

from functools import lru_cache

import numpy as np

from fx_monitor.research.c2.line_machine import LineBook, get_line_book
from fx_monitor.research.c2.lines import Line, placebo_twin
from fx_monitor.research.c2.profiles import P_H1, build_context_c2, build_store_c2
from tests.helpers.c2 import small_h1_ctx
from tests.helpers.realdata import real_h1

_O = np.full(400, 1.1000)


def _real(n, slope=0.0001):
    return Line(f"P3|HIGH|{n}|{n + 20}", "P3", "HIGH", "REAL", "H1", n, n + 20, n,
                1.1000 + 0.0001 * (n % 7), slope, n + 25, 3, 0)


def _twin(real, pool):
    return placebo_twin(real, pool, 1.1000, 0.0010, _O, _O, 0.0001)


def test_twin_deterministic():
    pool = [0.0001, -0.0002, 0.0003, 0.00005, -0.0001]
    a, b = _twin(_real(10), pool), _twin(_real(10), pool)
    assert a == b
    assert a.source == "PLACEBO" and a.line_id == "P|" + _real(10).line_id and a.n_touches == 0


def test_twin_shift_between_1_and_3_atr():
    for n in range(100):
        real = _real(n)
        twin = _twin(real, [])
        k = real.created_k
        ratio = abs(twin.price_at(k) - real.price_at(k)) / 0.0010
        assert 1.0 - 1e-9 <= ratio <= 3.0 + 1e-9
        assert twin.kind == ("HIGH" if twin.price_at(k) > 1.1000 else "LOW")


def test_twin_slope_from_pool():
    pool = [0.0001, -0.0002, 0.0003, 0.00005, -0.00015]
    real = _real(3, slope=0.00042)
    assert _twin(real, pool).slope in pool
    assert _twin(real, pool[:4]).slope == -real.slope


@lru_cache(maxsize=None)
def _short_book():
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 2400))
    return get_line_book(build_context_c2(P_H1, store), P_H1, "H1")


def test_pool_is_causal():
    def made(book: LineBook):
        return [x for x in book.created if x.source == "PLACEBO" and x.created_k <= 2399]

    long_ = get_line_book(small_h1_ctx(), P_H1, "H1")
    assert made(_short_book()) and made(_short_book()) == made(long_)


def test_slope_distribution_matched():
    """中央値は傾きの絶対値で比べる (符号つきの中央値は 0 に近く、比が意味を持たない)。"""
    book = get_line_book(small_h1_ctx(), P_H1, "H1")
    med = {s: float(np.median([abs(x.slope) for x in book.created if x.source == s]))
           for s in ("REAL", "PLACEBO")}
    assert 0.5 <= med["REAL"] / med["PLACEBO"] <= 2.0
