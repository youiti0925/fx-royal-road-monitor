"""手順DB(3): K14「ひげだけの抜けは崩れでない」の試験(作り物の足だけ。CORE K14 の確かめの文)。
今の表の K14 は step_bt_k14.row の k14_scene_held_fix、元の式は v7_reading/code/read.pull。両方に同じ足を入れる。
python -B -m pytest -q research_pdca/v7_scenes/code/step_db_test.py"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7dbbt", HERE / "code/step_bt_k14.py"); BT = importlib.util.module_from_spec(sp); sp.loader.exec_module(BT)
read = BT.read

# 買い: 上げ → 押し(安値 101.8)→ 前の山を超える上げ → 下げ。最後の 2 本の前に試す足を置く
CLOSES = [101, 102, 103, 104, 105, 104, 103, 102, 103, 104, 105, 106, 107, 106, 105, 104, 103]
PULL_LOW = 101.8


class Fake:
    def __init__(self, test_low, test_close, sg):
        c = CLOSES + [test_close, 103.0, 103.0]
        o = [c[0]] + c[:-1]
        h = [max(a, b) + .2 for a, b in zip(o, c)]
        l = [min(a, b) - .2 for a, b in zip(o, c)]
        l[len(CLOSES)] = test_low
        o, h, l, c = (np.array(v, float) for v in (o, h, l, c))
        if sg < 0: o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c          # 売りは上下をひっくり返す
        end = np.datetime64("2022-03-01T00:05", "ns") + np.arange(len(c)) * np.timedelta64(5, "m")
        self.arr = {t: (o, h, l, c) for t in ("M1", "M5", "H4", "D")}; self.end = {t: end for t in self.arr}; self.memo = {}

    def m(self, key, fn):
        if key not in self.memo: self.memo[key] = fn()
        return self.memo[key]

    def n_at(self, tf, T):
        return int(np.searchsorted(self.end[tf], T, "right"))


def run(test_low, test_close, sg):
    d = Fake(test_low, test_close, sg); T = d.end["M5"][-1]
    r = dict(id="試験", time_utc=str(T), side="買い" if sg > 0 else "売り", tf="M5",
             **{f"k14_{k}_held": "元" for k in ("m5", "scene", "h4", "d")})
    return read.pull(d, T, sg), BT.row(d, r)


@pytest.mark.parametrize("sg", [1, -1])
def test_wick_only_keeps_trend(sg):
    q, o = run(101.0, 102.5, sg)                       # ひげは線の 80 pips 先、終値は手前
    assert q["found"] and abs(q["px"] - (PULL_LOW if sg > 0 else 200 - PULL_LOW)) < 1e-9
    assert not q["broken"]
    assert o["k14_scene_held_fix"] == "○" and o["k14_item_held_fix"] == "○"


@pytest.mark.parametrize("sg", [1, -1])
def test_body_close_breaks(sg):
    q, o = run(101.0, 101.5, sg)                       # 終値が線の先
    assert q["broken"]
    assert o["k14_scene_held_fix"] == "×" and o["k14_item_held_fix"] == "×"
