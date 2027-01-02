"""作り物の足だけで outcome.py を確かめる。"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outcome as O

WHEN = "2022-03-01 00:00"


def bars(rows, start=WHEN):
    t = pd.date_range(start, periods=len(rows), freq="1min").values
    o, h, l = (np.array(x, float) for x in zip(*rows))
    return t, o, h, l


def test_target_first():
    r = O.walk(*bars([(100, 100.5, 99.9), (100, 101.0, 99.9), (100, 100, 98)]), "long", WHEN, 99, 101)
    assert r["result"] == "win" and r["exit_time"] == pd.Timestamp("2022-03-01 00:02")


def test_stop_first_and_short_mirror():
    assert O.walk(*bars([(100, 100.5, 99.0), (100, 102, 99.5)]), "long", WHEN, 99, 101)["result"] == "loss"
    assert O.walk(*bars([(100, 101.0, 99.5), (100, 100, 98)]), "short", WHEN, 101, 99)["result"] == "loss"
    assert O.walk(*bars([(100, 100.5, 99.0)]), "short", WHEN, 101, 99)["result"] == "win"


def test_same_bar_is_loss():
    r = O.walk(*bars([(100, 101.5, 98.5)]), "long", WHEN, 99, 101)
    assert r["result"] == "loss" and r["same_bar"] == 1


def test_bars_before_entry_ignored_and_open():
    r = O.walk(*bars([(100, 105, 95), (100, 100.5, 99.5)], "2022-02-28 23:59"), "long", WHEN, 99, 101)
    assert r["result"] == "open"
    assert np.isnan(O.score("open", "long", 100, 99, 101, 1)[0])


def test_window_guard():
    b = bars([(100, 100.5, 99.5)])
    for when in ("2022-02-10 23:59", "2023-02-01 00:00", "2025-07-01"):
        with pytest.raises(O.WindowError):
            O.walk(*b, "long", when, 99, 101)
    with pytest.raises(O.WindowError):
        O.walk(*bars([(100, 100, 100)] * 2, "2023-01-31 23:59"), "long", "2023-01-31 23:59", 99, 101)


def test_gap_score_wilson_run():
    assert O.walk(*bars([(98, 98.5, 97)]), "long", WHEN, 99, 101)["gap"] == 1
    pips, r = O.score("win", "long", 100, 99.9, 100.3, 1.0)
    assert pips == pytest.approx(29) and r == pytest.approx(2.9)
    pips, r = O.score("loss", "short", 100, 100.1, 99.7, 0.3)
    assert pips == pytest.approx(-10.3) and r == pytest.approx(-1.03)
    lo, hi = O.wilson(5, 10)
    assert (round(lo, 4), round(hi, 4)) == (0.2366, 0.7634)
    assert O.losing_run(["loss", "open", "loss", "win", "loss"]) == 2


def test_mfe_stops_before_stop_bar():
    import sweep as S
    t, o, h, l = bars([(100, 100.5, 99.5), (100, 102, 98)])
    assert S.mfe_price(t, h, l, "long", WHEN, 99) == 100.5          # 損切りの足の高値は使わない
    assert S.mfe_price(t, h, l, "short", WHEN, 101) == 99.5
    assert S.mfe_price(t, h, l, "long", WHEN, 99.6) is None
