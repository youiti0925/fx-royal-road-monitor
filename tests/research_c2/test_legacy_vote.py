"""旧アプリの多数決 (CYCLE2_PLAN 2.7)。"""

import sys
import types
from pathlib import Path

import numpy as np
import pytest

from fx_monitor.research.c2.legacy_vote import (
    ewm_mean,
    legacy_triggers,
    onsets,
    vote_from,
    vote_series,
)
from fx_monitor.research.c2.profiles import P_H1
from tests.helpers.c2 import small_h1_ctx
from tests.helpers.realdata import real_h1

_LEGACY = Path("/home/user/youiti0925/test/src/fx/indicators.py")


def test_ewm_matches_definition():
    np.testing.assert_array_equal(ewm_mean([1, 2, 3, 4], 0.5, 2), [np.nan, 1.5, 2.25, 3.125])


def _ind(**kw):
    base = {"rsi": 25.0, "macd": 2.0, "signal": 1.0, "hist": 1.0, "sma20": 2.0, "sma50": 1.0,
            "bb_pos": 0.5}
    base.update(kw)
    return {k: np.array([v]) for k, v in base.items()}


def test_vote_rule():
    v = vote_from(_ind())
    assert (v.buy[0], v.sell[0], v.action[0]) == (3, 0, 1)
    assert vote_from(_ind(rsi=50.0)).action[0] == 0
    # 買い 2・売り 1 は 3 票に届かない
    v = vote_from(_ind(bb_pos=0.9, rsi=50.0))
    assert v.buy[0] > v.sell[0] and v.action[0] == 0
    v = vote_from(_ind(rsi=75.0, macd=0.0, hist=-1.0, sma20=0.5, bb_pos=0.9))
    assert (v.sell[0], v.action[0]) == (4, -1)
    assert vote_from(_ind(rsi=np.nan, bb_pos=np.nan)).buy[0] == 2


def test_onset_only():
    assert onsets(np.array([0, 1, 1, 1, 0, -1, -1])) == [(1, "LONG"), (5, "SHORT")]


def test_stop_is_2_atr():
    ctx = small_h1_ctx()
    data = ctx.store.tfs["H1"]
    out = legacy_triggers(ctx, P_H1, "H1")
    assert out
    for t in out:
        assert t.k >= 50 and t.source == "REAL" and t.dup_of is None
        assert abs(data.bars.c[t.k] - t.stop) == pytest.approx(2.0 * data.atr[t.k])


def test_matches_legacy_app_when_available():
    if not _LEGACY.exists():
        pytest.skip("旧アプリのクローンがありません")
    pd = pytest.importorskip("pandas")
    # クローンの中に何も書かないよう、ソースを読んでその場で実行する (キャッシュを作らない)
    mod = types.ModuleType("legacy_indicators_ro")
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(_LEGACY.read_text(encoding="utf-8"), str(_LEGACY), "exec"), mod.__dict__)
        c = real_h1().c[:1500]
        df = pd.DataFrame({"close": c})
        mine = vote_series(c).action
        code = {"BUY": 1, "SELL": -1, "HOLD": 0}
        theirs = [code[mod.technical_signal(mod.build_snapshot("EURUSD", df.iloc[:k + 1]))]
                  for k in range(50, 1500)]
    finally:
        del sys.modules[mod.__name__]
    assert mine[50:].tolist() == theirs
    assert any(theirs)
