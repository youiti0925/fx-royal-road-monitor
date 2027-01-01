"""一度やった数え方の間違いを、もう 1 度やったら落ちる試験(所有者 M746「同じミスしないためにね」)。

1 つの試験 = 前にあった間違い 1 つ。答えは手で決めた(作り物の値動き。本物の値動きは開かない)。
数える道具 2 つ(設計者の道具と、別に書いた 2 つ目)の両方に同じ場面を渡し、どちらも手の答えと同じである事を見る。
一覧は docs/research/MISTAKES.csv。新しく数え方の間違いを見つけたら、直す前にここへ足し、落ちる事を見てから直す。
"""
import importlib.util
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
CODE = Path(__file__).resolve().parents[1] / "research_pdca/v7_scenes/code"
T0 = pd.Timestamp("2022-03-01T00:00")
SPREAD, K0, STOP, TARGET = 0.01, 200, 149.90, 150.20       # 買いの場面。売りは上下を返す


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, CODE / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


MINE, SECOND = _load("km_mine", "royal_engine_by_designer.py"), _load("km_second", "step_ed_engine.py")


def bars(edits, side, n=400):
    """150 円で動かない 1 分足に、edits {足: (始, 高, 安, 終)} を入れる。値段は「出る側」で書く。売りは 150 を中心に上下を返す。"""
    o, h, l, c = (np.full(n, 150.0) for _ in range(4))
    for k, v in edits.items():
        o[k], h[k], l[k], c[k] = v
    if side < 0:
        o, h, l, c = 300 - o, 300 - l, 300 - h, 300 - c
    d = pd.DataFrame({"t": T0 + pd.to_timedelta(np.arange(n), "min")})
    bid, ask = (0, SPREAD) if side > 0 else (-SPREAD, 0)     # 買いは Bid で、売りは Ask で出る
    for name, x in zip(("Open", "High", "Low", "Close"), (o, h, l, c)):
        d["Bid" + name], d["Ask" + name] = (x + bid).round(5), (x + ask).round(5)
    return d


def both(edits, side=1, style="xA"):
    d = bars(edits, side)
    five = d.set_index("t").resample("5min", label="right", closed="left").agg(
        {"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    MINE.load = lambda: (d, five)
    stop, target = (STOP, TARGET) if side > 0 else (300 - STOP, 300 - TARGET)
    a = MINE.Engine().sim(side, K0, stop, target, style)
    b = SECOND.Bars(d)
    k, px, why, _ = SECOND.run(b, SECOND.five(b), side, style, K0, stop, target, None)
    back = lambda x: None if x is None else round(x if side > 0 else 300 - x, 3)
    one = (a[0], None if a[0] == "まだ" else a[1] - K0, back(a[2]))
    two = ("形" if why in SECOND.SHAPE else why, None if k is None else k - K0, back(px))
    return one, two


def flat(px):
    return (px, px, px, px)


SIDES = pytest.mark.parametrize("side", [1, -1], ids=["買い", "売り"])


@SIDES
def test_target_jumped_over_pays_only_the_target(side):
    """利確を飛び越えて始まった足。始値で数えると、もうけを多く見る。利確の値段で数える。"""
    assert both({K0 + 10: (150.50, 150.60, 150.40, 150.50)}, side) == (("利確", 10, 150.20),) * 2


@SIDES
def test_shape_exit_after_jump_pays_only_the_target(side):
    """形が崩れて降りる足が、もう利確を越えて始まった。2026-12-31〜01-01 に設計者の道具が始値で数えていた(9 回)。"""
    e = {}
    for k in range(K0 - 20, K0 - 15): e[k] = flat(149.97)                    # 谷(右の 2 本は入る前に終わる)
    for k in range(K0, K0 + 5): e[k] = flat(149.95)                           # 5 分足の終値が谷を割る
    e[K0 + 5] = (150.50, 150.60, 150.40, 150.50)
    assert both(e, side, "xB") == (("形", 5, 150.20),) * 2


@SIDES
def test_stop_jumped_over_loses_the_open(side):
    """損切りを飛び越えて始まった足。損切りの値段で数えると、損を少なく見る。始値で数える。"""
    assert both({K0 + 10: (149.70, 149.75, 149.60, 149.70)}, side) == (("損切り", 10, 149.70),) * 2


@SIDES
def test_same_minute_hits_both_counts_as_loss(side):
    """同じ 1 分足で損切りにも利確にも届いた。どちらが先か分からないので、損切りで数える。"""
    assert both({K0 + 10: (150.0, 150.30, 149.80, 150.0)}, side) == (("損切り", 10, 149.90),) * 2


@SIDES
def test_entry_minute_itself_is_checked(side):
    """入った 1 分足の中で損切りに届いた。次の足から見ると、負けを見落とす。"""
    assert both({K0: (150.0, 150.05, 149.85, 150.0)}, side) == (("損切り", 0, 149.90),) * 2


@SIDES
def test_pivot_not_yet_known_is_not_used(side):
    """右の 2 本がまだ終わっていない谷。使うと、先の足を見た事になる。"""
    e = {}
    for k in range(K0 - 5, K0): e[k] = flat(149.97)                           # 谷の右は 1 本しか終わっていない
    for k in range(K0 + 5, K0 + 10): e[k] = flat(149.95)
    assert both(e, side, "xB") == (("まだ", None, None),) * 2


@SIDES
def test_close_equal_to_average_is_not_the_other_side(side):
    """終値が平均線と同じ値。2 つの道具が別々に決めていた。反対側に出るまで降りない。"""
    assert both({}, side, "xC") == (("まだ", None, None),) * 2


def test_missing_entry_minute_stops():
    """入る時刻の 1 分足が無い。黙って次の足で入ると、入れない値段で入った事になる。"""
    b = SECOND.Bars(bars({}, 1).drop(index=K0))
    with pytest.raises(ValueError):
        b.entry_index(T0 + pd.Timedelta(minutes=K0))
