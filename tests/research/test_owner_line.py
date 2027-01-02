from __future__ import annotations

import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from fx_monitor.live.atr import atr
from fx_monitor.live.candle import Candle
from fx_monitor.live.pivots_v2 import detect_multi_scale_pivots
from fx_monitor.live.structure_detector import detect_extreme_anchored_trendline
from fx_monitor.research.owner_line import OwnerLineState, owner_line_state
from tests.helpers.realdata import small_real

ROOT = Path(__file__).resolve().parents[2]
PIP = 1e-4


def test_matches_direct_call():
    bars = small_real()[0]
    rng = np.random.default_rng(0)
    lines = 0
    for k in rng.choice(np.arange(59, len(bars)), size=50, replace=False).tolist():
        window = [Candle(t=datetime.fromtimestamp(int(bars.t[i]), timezone.utc),
                         o=float(bars.o[i]), h=float(bars.h[i]), l=float(bars.l[i]),
                         c=float(bars.c[i])) for i in range(k - 59, k + 1)]
        a = atr(window, period=14)
        pivots = detect_multi_scale_pivots(window, atr_m5=a)
        state = owner_line_state(bars, k, PIP)
        for kind, got in (("HIGH", state.res), ("LOW", state.sup)):
            top = detect_extreme_anchored_trendline(
                pivots, kind=kind, min_duration_bars=20, min_additional_touches=1.5,
                tolerance_pip=max(0.5, a / PIP * 0.6), top_k=1, direction_aware=True,
                swing_weight=1.0, micro_weight=0.7)
            if top is None:
                assert got is None
                continue
            lines += 1
            assert got.slope_pip_per_bar == top.slope_pip_per_bar
            assert got.price_last == top.intercept_price + top.slope_pip_per_bar * PIP * 59
    assert lines > 0


def test_window_too_short_is_none():
    bars = small_real()[0]
    assert owner_line_state(bars, 58, PIP) is None
    assert isinstance(owner_line_state(bars, 59, PIP), OwnerLineState)


def test_existing_modules_untouched():
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        pytest.skip("git がない")
    done = subprocess.run(
        ["git", "diff", "--quiet", "HEAD", "--", "src/fx_monitor/live", "src/fx_monitor/corpus"],
        cwd=ROOT,
    )
    assert done.returncode == 0
