from __future__ import annotations

import math

from fx_monitor.structure.candles import body_kind, confirm_kind, is_engulf, is_pin

PIP = 1e-4


def _one(o, h, l, c):
    return [o], [h], [l], [c]


def test_pin_needs_wick():
    flat = _one(1.1, 1.1, 1.1, 1.1)
    assert not is_pin(*flat, 0, "UP", PIP)
    assert not is_pin(*flat, 0, "DOWN", PIP)
    pin = _one(1.1010, 1.1011, 1.1000, 1.1011)
    assert is_pin(*pin, 0, "UP", PIP)
    assert not is_pin(*pin, 0, "DOWN", PIP)
    short = _one(1.1001, 1.1001, 1.1000, 1.1001)  # 下ヒゲ 1.0 pip
    assert not is_pin(*short, 0, "UP", PIP)


def test_engulf_and_body():
    up = ([1.1010, 1.1004], [1.1011, 1.1013], [1.1004, 1.1003], [1.1005, 1.1012])
    assert is_engulf(*up, 1, "UP")
    assert not is_engulf(*up, 1, "DOWN")
    assert not is_engulf(*up, 0, "UP")
    down = ([1.1005, 1.1011], [1.1011, 1.1012], [1.1004, 1.1002], [1.1010, 1.1003])
    assert is_engulf(*down, 1, "DOWN")
    assert not is_engulf(*down, 1, "UP")

    bar = _one(1.1000, 1.1010, 1.1000, 1.1010)
    body = 1.1010 - 1.1000  # ちょうど 10 pips (しきい値と同じ値)
    assert body_kind(*bar, 0, body, "UP")
    assert not body_kind(*bar, 0, 10.1 * PIP, "UP")
    assert not body_kind(*bar, 0, math.nan, "UP")
    assert not body_kind(*bar, 0, body, "DOWN")


def test_confirm_kind_priority():
    bars = ([1.1010, 1.1004], [1.1011, 1.1025], [1.1004, 1.1003], [1.1005, 1.1024])
    assert is_engulf(*bars, 1, "UP")
    assert confirm_kind(*bars, 1, 10 * PIP, "UP", PIP) == "BODY"
    assert confirm_kind(*bars, 1, 100 * PIP, "UP", PIP) == "ENGULF"
