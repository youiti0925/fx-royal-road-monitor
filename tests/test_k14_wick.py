"""K14「ひげだけ越えた時は崩れと見なさない」(CORE.csv の確かめ方)。作った足に手で答えを付けて、答えを作ったプログラムを通す。
実験。観測専用 / 売買未使用。本物の値段も勝ち負けも読まない。"""
import importlib.util
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy"); pytest.importorskip("pandas")
CODE = Path(__file__).resolve().parents[1] / "research_pdca/v7_scenes/code"


@pytest.fixture(scope="module")
def M():
    old = list(sys.path); sys.path[:0] = [str(CODE), str(CODE.parents[1] / "v7_reading/code")]
    sp = importlib.util.spec_from_file_location("k14_cols", CODE / "step_fa2_cols.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    yield m
    sys.path[:] = old


class Bars:
    """15 分足だけの作り物。足 j の終わり = 15*(j+1) 分。"""
    def __init__(self, hlc):
        h, l, c = (np.array(x, float) for x in zip(*hlc)); o = np.r_[c[0], c[:-1]]
        end = np.datetime64("2022-09-01T00:00", "ns") + np.arange(1, len(c) + 1) * np.timedelta64(15, "m")
        self.arr, self.end = {"M15": (o, h, l, c)}, {"M15": end}

    def n_at(self, tf, T):
        return int(np.searchsorted(self.end[tf], T, "right"))


# 上げの形(高値, 安値, 終値)。山 = 2 本目と 7 本目、間の一番安い安値 = 100.2(4 本目)。その後に戻る。
UP = [(100.4, 100.0, 100.3), (100.7, 100.3, 100.6), (101.0, 100.5, 100.8), (100.8, 100.4, 100.5), (100.6, 100.2, 100.4), (100.9, 100.4, 100.8),
      (101.2, 100.8, 101.1), (101.5, 101.0, 101.3), (101.3, 100.9, 101.0), (101.0, 100.6, 100.7)]
WICK, CLOSE, EQUAL = (100.7, 100.0, 100.5), (100.7, 100.0, 100.1), (100.7, 100.0, 100.2)


def answer(M, monkeypatch, last, sg):
    bars = UP + [last, (100.7, 100.3, 100.6)]; tops = {2, 7}
    if sg < 0: bars = [(201 - l, 201 - h, 201 - c) for h, l, c in bars]
    d = Bars(bars)
    monkeypatch.setattr(M.read, "pivots", lambda d, tf: (tops, set()) if sg > 0 else (set(), tops))
    return M.k14_pack(d, "M15", M.level(d, d.end["M15"][-1], "M15", sg, False))


@pytest.mark.parametrize("sg,px", [(1, 100.2), (-1, 100.8)])
def test_a_wick_alone_is_not_a_break(M, monkeypatch, sg, px):
    a = answer(M, monkeypatch, WICK, sg)
    assert (a["ans"], a["px"], a["brk"]) == ("○", px, "")


@pytest.mark.parametrize("sg,px", [(1, 100.2), (-1, 100.8)])
def test_a_close_beyond_is_a_break(M, monkeypatch, sg, px):
    a = answer(M, monkeypatch, CLOSE, sg)
    assert (a["ans"], a["px"], a["brk"]) == ("×", px, "2022-09-01T02:45")


@pytest.mark.parametrize("sg", [1, -1])
def test_a_close_exactly_on_it_is_not_a_break(M, monkeypatch, sg):
    assert answer(M, monkeypatch, EQUAL, sg)["ans"] == "○"
