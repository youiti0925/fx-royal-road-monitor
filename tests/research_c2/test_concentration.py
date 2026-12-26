"""偏りの警告 (CYCLE2_PLAN 3.6・3.9)。"""

import numpy as np
import pytest

from fx_monitor.research.c2.concentration import concentration


def _warnings(r, labels, kind):
    out = concentration(np.array(r, dtype=float), {"block_a": np.array(labels)})
    return [w for w in out if w.kind == kind]


def test_pnl_share_over_half():
    r = [3.0, 3.0, 1.0, 1.0, 1.0, 1.0]
    w = _warnings(r, [1, 1, 2, 2, 3, 3], "PNL")
    assert [x.bucket for x in w] == ["1"]
    assert w[0].share == pytest.approx(0.6)


def test_exactly_half_no_warning():
    assert _warnings([5.0, 3.0, 2.0], [1, 2, 3], "PNL") == []


def test_count_share():
    w = concentration(np.ones(10), {"session": np.array(["NY"] * 6 + ["LONDON"] * 4)})
    count = [x for x in w if x.kind == "COUNT"]
    assert [x.bucket for x in count] == ["NY"] and count[0].share == pytest.approx(0.6)


def test_zero_total_no_warning():
    assert _warnings([1.0, -1.0, 2.0, -2.0], [1, 2, 3, 4], "PNL") == []
