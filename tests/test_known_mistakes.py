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


def quoted(moves, n=400):
    """買値(Bid)と売値(Ask)を別々に書ける足。moves = {足: {列: 値段}}。書かない所は Bid 150.00・Ask 150.01 で動かない。"""
    d = pd.DataFrame({"t": T0 + pd.to_timedelta(np.arange(n), "min")})
    for side, px in (("Bid", 150.0), ("Ask", 150.0 + SPREAD)):
        for c in ("Open", "High", "Low", "Close"):
            d[side + c] = px
    for k, v in moves.items():
        for c, px in v.items():
            d.loc[k, c] = px
    return d


def raw(moves, side, stop, target):
    d = quoted(moves)
    five = d.set_index("t").resample("5min", label="right", closed="left").agg(
        {"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    MINE.load = lambda: (d, five)
    a = MINE.Engine().sim(side, K0, stop, target, "xA")
    b = SECOND.Bars(d)
    k, px, why, _ = SECOND.run(b, SECOND.five(b), side, "xA", K0, stop, target, None)
    return (a[0], None if a[0] == "まだ" else a[1] - K0), (why, None if k is None else k - K0)


WRONG_SIDE = [
    # 売りは Ask で出る。損切りは Ask の高値、利確は Ask の安値で見る
    ("売りの損切りは Ask の高値だけで届く", -1, 150.12, 149.74, {"BidHigh": 150.10, "AskHigh": 150.12}, ("損切り", 10)),
    ("売りの損切りに Bid の高値だけ届いても届かない", -1, 150.12, 149.74, {"BidHigh": 150.12, "AskHigh": 150.11}, None),
    ("売りの利確に Bid の安値だけ届いても届かない", -1, 150.12, 149.74, {"BidLow": 149.74, "AskLow": 149.76}, None),
    ("売りの利確は Ask の安値で届く", -1, 150.12, 149.74, {"BidLow": 149.72, "AskLow": 149.74}, ("利確", 10)),
    # 買いは Bid で出る。損切りは Bid の安値、利確は Bid の高値で見る
    ("買いの利確に Ask の高値だけ届いても届かない", 1, 149.90, 150.30, {"BidHigh": 150.299, "AskHigh": 150.31}, None),
    ("買いの利確は Bid の高値で届く", 1, 149.90, 150.30, {"BidHigh": 150.30, "AskHigh": 150.31}, ("利確", 10)),
    ("買いの損切りは Bid の安値だけで届く", 1, 149.90, 150.30, {"BidLow": 149.90, "AskLow": 149.92}, ("損切り", 10)),
    ("買いの損切りに Ask の安値だけ届いても届かない", 1, 149.90, 150.30, {"BidLow": 149.91, "AskLow": 149.90}, None),
]


@pytest.mark.parametrize("name,side,stop,target,bar,want", WRONG_SIDE, ids=[x[0] for x in WRONG_SIDE])
def test_stop_and_target_look_at_the_price_you_can_exit_at(name, side, stop, target, bar, want):
    """届いたかを、出られない側の値段(買いなのに売値、売りなのに買値)で見る間違い。2027-01-02 の点検で、前の試験ではこの間違いが 1 つも落ちないと分かった。"""
    one, two = raw({K0 + 10: bar}, side, stop, target)
    assert one == two
    assert one == want if want else one[0] not in ("損切り", "利確")


# ---------------- F838:同じ値段の足が 2 本並ぶ山・谷が消えていた(X3318 の利確 133.709) ----------------
TIE = [9, 9, 7, 5, 6, 5, 6, 7, 8, 9]                       # 左右 3 本の谷。足 3 と足 5 が同じ 5 で並ぶ。先の足 3 だけを谷とする(今まで通り)
TIE_LEFT_LOWER = [4, 7, 8, 5, 6, 5, 6, 7, 8]               # 足 3 と 5 が同じ 5。足 3 は左 3 本の中に 4 があるので谷でない。足 5 の左 3 本は 8・5・6


def _tie():
    return _load("km_tie", "pivots_tie_by_designer.py")


def test_f838_a_tied_low_is_still_one_valley():
    P = _tie()
    low = lambda a: {j for j in P.side([-x for x in a], 3)}
    assert low(TIE) == {3}
    assert {j for j in P.old_side([-x for x in TIE_LEFT_LOWER], 3)} == set()      # 前の決まりでは消える
    assert low(TIE_LEFT_LOWER) == {5}


def test_f838_mountains_are_the_mirror_and_plain_ones_do_not_move():
    P = _tie()
    assert P.side([-x for x in TIE_LEFT_LOWER], 3) == P.side([10 - x for x in TIE_LEFT_LOWER], 3) == {5}
    plain = [1, 2, 3, 9, 3, 2, 1, 2, 3, 8, 3, 2, 1]
    assert P.side(plain, 3) == P.old_side(plain, 3) == {3, 9}


# ---------------- F846:帯のまとめが安い方から順だったので、裏返すと帯の切れ目が変わった ----------------
def _bands(tips, look=100):
    """谷だけの作り物(先端 = tips。番号が大きいほど新しい)を、本物の zones98 に通す。普段の値幅 1.0 → まとめる幅 0.5。"""
    import ast
    import types

    src = (CODE / "step_gb7.py").read_text(encoding="utf-8")
    f = next(x for x in ast.parse(src).body if isinstance(x, ast.FunctionDef) and x.name == "zones98")
    g = {"ON": {"on98": True}, "TIES": [0]}
    exec(compile(ast.Module([f], []), "zones98", "exec"), g)
    n = len(tips) + 1
    low = np.array([*tips, 0.0])
    d = types.SimpleNamespace(n_at=lambda tf, T: n, arr={"H1": (low, low, low, low)}, X={"atr": {"H1": np.ones(n)}}, off={})
    read = types.SimpleNamespace(pivots=lambda d, tf: ([], range(len(tips))), WING={"H1": 1})
    m = types.SimpleNamespace(zones=None, np=np, read=read, EPS=1e-9, Z=0.001)
    return [(round(lo, 3), round(hi, 3)) for lo, hi, _ in g["zones98"](m)(d, None, "H1", look)[0]]


def test_f846_bands_are_the_same_when_prices_are_flipped():
    # 手の答え: 0.40 と 0.50 が一番近い → 次は 0.85(差 0.45)の方が 0.00(差 0.50)より近い → {0.40 0.50 0.85} と {0.00}
    tips = [0.00, 0.40, 0.50, 0.85]
    a = _bands(tips)
    assert [(round(x, 2), round(y, 2)) for x, y in a] == [(0.0, 0.0), (0.4, 0.85)]      # 安い方から順なら (0.0, 0.5) (0.85, 0.85)
    flipped = _bands([10 - x for x in tips])
    assert sorted((round(10 - y, 2), round(10 - x, 2)) for x, y in flipped) == [(0.0, 0.0), (0.4, 0.85)]


def test_f846_a_band_is_never_wider_than_half():
    assert all(y - x <= 0.5 + 1e-6 for x, y in _bands([0.0, 0.3, 0.6, 0.9, 1.2, 1.5]))


# ---------------- F839 F847:4 時間足の向きが入る向きと同じなのに、戻りの帯が「波が無い」になっていた ----------------
def test_f847_same_4h_direction_never_says_there_is_no_wave():
    import pandas as pd

    rd = lambda f: pd.read_csv(CODE.parent / "tables" / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
    it, g = rd("step_ck_items3.csv.gz"), rd("step_gb7_cols.csv.gz")
    g = g.loc[it.index]
    now = g["K08_理由"].str.extract(r"4時間足=(上|下|様子見)")[0]
    assert now.notna().all()
    same = now == g["向き"].map({"買い": "上", "売り": "下"})
    assert same.sum() > 500
    assert not (same & (it["K31"] == "対象外")).any()
