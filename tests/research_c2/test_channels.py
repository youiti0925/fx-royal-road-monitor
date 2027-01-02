"""チャネルと収束 (CYCLE2_PLAN 2.5)。"""

import numpy as np
import pytest

from fx_monitor.research.c2.channels import best_channel, channels_at
from fx_monitor.research.c2.lines import Line
from tests.helpers.synth import bars_from_ohlc

PIP = 0.0001


def _line(kind, p0, slope, source="REAL", i0=0, name=None):
    return Line(name or f"{kind}|{p0}", "P3", kind, source, "H1", i0, i0 + 10, 0, p0, slope,
                i0 + 12, 3, 0)


def _bars(closes):
    return bars_from_ohlc([(c, c + PIP, c - PIP, c) for c in closes], tf="H1")


def _run(lines, closes, k):
    return channels_at(lines, _bars(closes), np.full(len(closes), 10 * PIP), k, PIP)


def test_parallel_channel():
    lines = [_line("HIGH", 1.1050, PIP), _line("LOW", 1.1000, PIP)]
    out = _run(lines, [1.1025 + PIP * i for i in range(40)], 39)
    assert len(out) == 1
    assert out[0].ch_type == "PARALLEL" and out[0].ratio == pytest.approx(1.0)
    assert out[0].n_ov == 40 and out[0].to_apex is None
    assert best_channel(out, "REAL") == out[0] and best_channel(out, "PLACEBO") is None


_TRI = [_line("HIGH", 1.1100, -PIP), _line("LOW", 1.1000, PIP)]


def test_converging_triangle():
    out = _run(_TRI, [1.1050] * 47, 30)
    assert len(out) == 1 and out[0].ch_type == "CONVERGING"
    assert out[0].ratio == pytest.approx(0.4)
    assert out[0].to_apex == pytest.approx(20.0)


def test_converging_rejected_when_too_narrow():
    assert _run(_TRI, [1.1050] * 47, 46) == []


def test_containment_below_085_rejected():
    lines = [_line("HIGH", 1.1050, 0.0), _line("LOW", 1.1000, 0.0)]
    closes = [1.1070] * 7 + [1.1025] * 33
    assert _run(lines, closes, 39) == []
    assert len(_run(lines, [1.1070] * 6 + [1.1025] * 34, 39)) == 1


def test_overlap_min_20():
    lines = [_line("HIGH", 1.1050, 0.0), _line("LOW", 1.1000, 0.0)]
    assert _run(lines, [1.1025] * 30, 18) == []
    assert len(_run(lines, [1.1025] * 30, 19)) == 1


def test_real_and_placebo_never_paired():
    lines = [_line("HIGH", 1.1050, 0.0), _line("LOW", 1.1000, 0.0),
             _line("HIGH", 1.1060, 0.0, "PLACEBO"), _line("LOW", 1.0990, 0.0, "PLACEBO")]
    out = _run(lines, [1.1025] * 30, 29)
    assert len(out) == 2
    assert all(x.upper.source == x.lower.source == x.source for x in out)
