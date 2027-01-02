"""斜め線の対象 (CYCLE2_PLAN 2.3)。"""

import subprocess
from pathlib import Path

import numpy as np
import pytest

from fx_monitor.research.c2.lines import (
    Line,
    body_violations,
    owner_lines_at,
    p3_candidates,
    p3_lines_at,
)
from fx_monitor.research.owner_line import owner_line_state
from fx_monitor.structure.waves import WavePivot
from tests.helpers.c2 import small_h1_ctx

ROOT = Path(__file__).resolve().parents[2]


def _piv(i, price, kind="H", conf=None):
    return WavePivot(i, i * 3600, price, kind, (i + 1 if conf is None else conf, None, None), 0,
                     False)


def test_price_at():
    line = Line("x", "P3", "HIGH", "REAL", "H1", 0, 10, 10, 1.1000, 0.0001, 10, 3, 0)
    assert line.price_at(15) == pytest.approx(1.1005)


def test_body_violations_counts_bodies_only():
    o = np.array([1.0990, 1.1002, 1.0995, 1.0995, 1.0995, 1.0995])
    c = np.array([1.0990, 1.0998, 1.1002, 1.0996, 1.0996, 1.0996])
    h = np.maximum(o, c)
    h[3] = 1.1005  # ヒゲだけ
    assert body_violations("HIGH", 0, 5, lambda j: np.full(len(j), 1.1000), o, c, 0.0001) == 2


def test_owner_lines_abs_index():
    ctx = small_h1_ctx()
    data = ctx.store.tfs["H1"]
    seen = 0
    for k in range(2400, 2501, 20):
        state = owner_line_state(data.bars, k, ctx.pip)
        lines = owner_lines_at(data.bars, "H1", k, ctx.pip)
        for ln in lines:
            ol = state.res if ln.kind == "HIGH" else state.sup
            assert ln.i1 <= k and k - 59 <= ln.i0
            assert ln.price_at(k) == ol.price_last
            assert ln.created_k == k and ln.line_id == f"OWNER|{ln.kind}|{ln.i0}|{ln.i1}"
            seen += 1
        assert lines == owner_lines_at(data.bars, "H1", k, ctx.pip, float(data.atr[k]))
    assert seen > 0


def test_owner_detector_untouched():
    out = subprocess.run(
        ["git", "diff", "786f3e0", "--", "src/fx_monitor/live/structure_detector.py",
         "src/fx_monitor/research/owner_line.py"],
        cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout == ""


def test_p3_three_touches():
    piv = [_piv(0, 1.1000), _piv(20, 1.1010), _piv(30, 1.1100), _piv(40, 1.1020)]
    out = p3_candidates(piv, 0.0001)
    a, b, touches = out[0]
    assert (a.i, b.i, touches) == (0, 40, 3)
    assert (b.price - a.price) / (b.i - a.i) == pytest.approx(0.00005)
    assert (out[1][0].i, out[1][1].i) == (0, 20)
    assert len(out) == 2


def test_p3_min_sep():
    # 端点の間が 9 本の組しか 3 点を通らない
    piv = [_piv(0, 1.1000), _piv(5, 1.1000), _piv(9, 1.1000)]
    assert p3_candidates(piv, 0.0001) == []
    wider = [_piv(0, 1.1000), _piv(5, 1.1000), _piv(10, 1.1000)]
    assert [(a.i, b.i) for a, b, _ in p3_candidates(wider, 0.0001)] == [(0, 10)]


def test_p3_uses_only_confirmed():
    ctx = small_h1_ctx()
    data = ctx.store.tfs["H1"]
    conf = {(p.i, p.kind): p.conf[0] for p in data.waves.by_level[0]}
    seen = 0
    for k in range(500, 3000, 100):
        for ln in p3_lines_at(data.waves, data.bars, data.atr, "H1", k, ctx.pip):
            pk = "H" if ln.kind == "HIGH" else "L"
            assert conf[(ln.i0, pk)] <= k and conf[(ln.i1, pk)] <= k
            assert ln.created_k == k and ln.n_touches >= 3
            seen += 1
    assert seen > 0
