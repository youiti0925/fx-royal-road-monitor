"""プロファイル・区分・ストア (CYCLE2_PLAN 0B・1.4)。実データは件数と範囲だけを見る。"""

from datetime import datetime

import numpy as np
import pytest

from fx_monitor.research import splits
from fx_monitor.research.c2.profiles import (
    P_H1,
    P_M5,
    block_id,
    build_store_c2,
    month_id,
    nights_held,
    split_of,
    truncate_for_split,
)
from fx_monitor.research.factors import compute_factors
from tests.helpers.c2 import small_h1_ctx
from tests.helpers.realdata import real_h1


def _t(text: str) -> int:
    return int(datetime.fromisoformat(text).timestamp())


def test_split_boundaries_h1():
    assert split_of(P_H1, 1725224399) == "WARMUP"
    assert split_of(P_H1, 1725224400) == "DISCOVERY"
    assert split_of(P_H1, 1768773600) == "VALIDATION"
    assert split_of(P_H1, 1783285200) == "LOCKBOX"
    assert split_of(P_H1, 1797955201) == "AFTER"


def test_split_boundaries_m5_equal_c1():
    assert P_M5.t_discovery_start == splits.T_DISCOVERY_START
    assert P_M5.t_validation_start == splits.T_VALIDATION_START
    assert P_M5.t_data_end == splits.T_DATA_END
    assert P_M5.t_lockbox_start is None
    assert split_of(P_M5, P_M5.t_data_end) == "VALIDATION"
    assert split_of(P_M5, P_M5.t_data_end + 1) == "AFTER"


def test_real_h1_counts():
    t_close = real_h1().t_close.tolist()
    names = np.array([split_of(P_H1, t) for t in t_close])
    order = ("WARMUP", "DISCOVERY", "VALIDATION", "LOCKBOX")
    assert [int(np.sum(names == s)) for s in order] == [3044, 8500, 2820, 2892]
    months = [len({month_id(t) for t, s in zip(t_close, names) if s == name})
              for name in order[1:]]
    assert months == [17, 7, 6]
    assert block_id("month", t_close[0]) == 202403
    with pytest.raises(ValueError):
        block_id("year", t_close[0])


def test_no_lockbox_path():
    bars = real_h1()
    with pytest.raises(ValueError):
        truncate_for_split(P_H1, "LOCKBOX", bars)
    assert truncate_for_split(P_H1, "VALIDATION", bars).t_close[-1] <= 1783285200
    assert truncate_for_split(P_H1, "DISCOVERY", bars).t_close[-1] <= 1768773600


def test_nights_held():
    entry = _t("2026-01-20T15:00:00Z")
    assert nights_held(entry, _t("2026-01-20T21:00:00Z")) == 0
    assert nights_held(entry, _t("2026-01-20T22:00:00Z")) == 1
    assert nights_held(entry, _t("2026-01-22T23:00:00Z")) == 3


def test_h1_store_has_empty_m5():
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 500))
    assert len(store.tfs["M5"].bars) == 0 and len(store.tfs["M15"].bars) == 0
    assert store.tfs["H1"].waves is not None
    assert store.tfs["W1"].waves is None
    with pytest.raises(ValueError):
        build_store_c2(P_M5, m5=None, h1=real_h1())


def test_existing_factors_run_on_h1():
    row = compute_factors(small_h1_ctx(), "H1", 2500, "LONG")
    assert len(row) == 245
