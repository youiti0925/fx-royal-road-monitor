"""arith.py の計算を作り物の足だけで確かめる。本物の値段は読まない。 python test_arith.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

import arith


def bars(rows, spread=0.01):
    """rows = [(始値, 高値, 安値)](bid)。"""
    o, h, l = (np.array([r[k] for r in rows], float) for k in range(3))
    t = np.datetime64("2000-01-01T00:00") + np.arange(len(rows)) * np.timedelta64(1, "m")
    return dict(t=t, bo=o, bh=h, bl=l, ao=o + spread, ah=h + spread, al=l + spread)


def close(a, b):
    assert abs(a - b) < 1e-9, (a, b)


D = "2000-01-01 00:01"      # 判断の時。0番の足は見ない


def test():
    # 買い: 判断の前の足(0番)で損切りに届いていても数えない。次に利確
    b = bars([(100, 103, 90), (100, 100.5, 99.5), (100.5, 102.1, 100.4)])
    res, when, r = arith.resolve(b, "long", D, 100.0, 99.0, 102.0, 0.01, 0.0)
    assert res == "win" and when == b["t"][2]
    close(r, (102 - 100.01) / 1.0)
    # 同じ足で両方 → 負け
    b = bars([(100, 100, 100), (100, 102.5, 98.5)])
    res, _, r = arith.resolve(b, "long", D, 100.0, 99.0, 102.0, 0.01, 0.01)
    assert res == "loss"
    close(r, (99 - 100.01 - 0.01) / 1.0)
    # 始値が損切りを飛び越えた → 始値で出る
    b = bars([(100, 100, 100), (98.0, 98.2, 97.9)])
    close(arith.resolve(b, "long", D, 100.0, 99.0, 102.0, 0.0, 0.0)[2], -2.0)
    # 売りは ask で出る: bid の高値 100.995 は ask 101.005 で損切り 101 に届く
    b = bars([(100, 100, 100), (100, 100.995, 99.8)])
    res, _, r = arith.resolve(b, "short", D, 100.0, 101.0, 98.0, 0.01, 0.0)
    assert res == "loss"
    close(r, -1.0)
    # 届かなければ未決着
    assert arith.resolve(bars([(100, 100, 100), (100, 100.1, 99.9)]), "short", D, 100.0, 101.0, 98.0, 0.01, 0)[0] == "open"
    # 損益がゼロになる勝率: 損切り10pips 利確20pips、費用0 → 1/3。差2pips → 12/30
    close(arith.breakeven("long", 100.0, 99.9, 100.2, 0.0, 0.0), 1 / 3)
    close(arith.breakeven("long", 100.0, 99.9, 100.2, 0.02, 0.0), 0.4)
    close(arith.breakeven("short", 100.0, 100.1, 99.8, 0.02, 0.0), 1 / 3)
    # 幅と必要な回数
    lo, hi = arith.wilson(70, 100)
    assert 0.60 < lo < 0.61 and 0.78 < hi < 0.79
    assert arith.needed(0.7, 0.10) == 81 and arith.needed(0.7, 0.20) == 21
    # 持っている間は入らない
    t = np.array([1, 2, 5, 6, 9])
    assert arith.one_at_a_time(t, [4, 3, None, 8, 10]) == [True, False, True, False, False]
    # にせの線: 上にしか抜けない作り物。抜けた足は線+ATR×0.3 以上
    rng = np.random.default_rng(1)
    x = dict(c=np.arange(0.0, 50.0), atr=np.ones(50))
    i = arith.fake_line_entry(rng, x, "long", 10.0, 0)
    assert i is None or 0 < i < 50
    assert arith.fake_line_entry(rng, dict(c=np.zeros(200), atr=np.ones(200)), "long", 10.0, 0) is None
    # K14: 押し安値をひげだけで割っても向きは同じ。終値で割ると変わる
    import pandas as pd

    import structure as S
    h = [10, 9, 8, 9, 10, 11, 12, 11, 10, 9, 10, 11, 12, 13, 14]
    l = [x - 1 for x in h]
    c = [x - 0.5 for x in h]
    d = pd.DataFrame(dict(h=h, l=l, c=c), dtype=float)
    assert S.push_states(d, 2)[0][-1] == "up"
    wick = pd.concat([d, pd.DataFrame(dict(h=[13.0], l=[7.0], c=[12.0]))], ignore_index=True)
    body = pd.concat([d, pd.DataFrame(dict(h=[13.0], l=[7.0], c=[7.5]))], ignore_index=True)
    assert S.push_states(wick, 2)[0][-1] == "up" and S.push_states(body, 2)[0][-1] == "down"
    print("test_arith OK")


if __name__ == "__main__":
    test()
