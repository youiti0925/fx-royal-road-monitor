"""実験。観測専用 / READY通知不可 / 売買未使用。
準備(今の合図)の後、切り替わりを確かめてから入る 2 案(所有者 M515)。signals.py・exits.py は変えない。
入るかどうかだけを出す。出方・勝ち負けは出さない。決め事は ASSUMPTIONS.csv の A33〜A38。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                             # noqa: E402
import pandas as pd                                            # noqa: E402
from signals import PIP                                        # noqa: E402

WAIT, GAP, EPS = 20, np.timedelta64(60, "m"), 1e-9


_CACHE = {}


def arrays(d, x, side):
    """売りは符号を反転して買いと同じ形にする。同じ足の組は 1 回だけ作る。"""
    hit = _CACHE.get(side)
    if hit is None or hit[0] is not d or hit[1] is not x:
        _CACHE[side] = hit = (d, x, _arrays(d, x, side))
    return hit[2]


def _arrays(d, x, side):
    sg = 1 if side == "buy" else -1
    o, c = sg * d.o.values, sg * d.c.values
    h = d.h.values if sg > 0 else -d.l.values
    exit_low = d.l.values if sg > 0 else -d.ah.values            # 損切りを見る側(A18)
    ask = d.ao.values if sg > 0 else -d.o.values                 # 入る値段(反転後)
    y = dict(sma20=sg * x["sma20"], sma200=sg * x["sma200"],
             inner=x["l1"] if sg > 0 else -x["u1"], stop=x["l2"] if sg > 0 else -x["u2"],
             target=x["u2"] if sg > 0 else -x["l2"])
    return sg, o, h, c, exit_low, ask, y


def pullback_high(o, h, c, sma20, k, b):
    """A34。戻り値 = (高さ(反転後), その足, 山があったか)。k までの足だけを使う。"""
    p = b - 1
    while p > 0 and c[p] < sma20[p]:
        p -= 1
    for j in range(k - 2, p, -1):
        if h[j] >= h[j - 2:j].max() and h[j] > h[j + 1:j + 3].max():
            return float(h[j]), j, True
    return float(h[k]), k, False


def confirm(d, x, k, b, side, how):
    """k = 準備の足、b = 下抜けの足、how = "now"(今の形)/ "M" / "H"。"""
    sg, o, h, c, low, ask, y = arrays(d, x, side)
    t = d.t.values
    level = level_bar = pivot = None
    if how == "H":
        level, level_bar, pivot = pullback_high(o, h, c, y["sma20"], k, b)

    def out(status, j):
        r = dict(status=status, j=j, wait=j - k, level=None if level is None else sg * level, level_bar=level_bar, pivot=pivot)
        if status in ("entered", "skipped_past_target"):
            entry = float(ask[j + 1])
            r.update(entry=sg * entry, stop=float(sg * y["stop"][j]), target=float(sg * y["target"][j]),
                     stop_pips=(entry - y["stop"][j]) / PIP, target_pips=(y["target"][j] - entry) / PIP,
                     spread_pips=float(d.ao.iat[j + 1] - d.o.iat[j + 1]) / PIP,
                     touched="○" if low[j] <= y["stop"][j] + EPS else "×")
        return r

    def enter(j):
        if j + 1 >= len(d):
            return out("data_end", j)
        return out("skipped_past_target" if ask[j + 1] >= y["target"][j] - EPS else "entered", j)

    if how == "now":
        return enter(k)
    for j in range(k + 1, k + WAIT + 1):
        if j >= len(d):
            return out("data_end", j - 1)
        if t[j] - t[j - 1] >= GAP:
            return out("cancel_gap", j)
        if c[j] < y["inner"][j] - EPS:
            return out("cancel_below", j)
        if how == "M":
            turned = c[j] > o[j] + EPS and c[j] > y["sma20"][j] + EPS
        else:
            turned = c[j] > level + EPS
        if turned and y["stop"][j] > y["sma200"][j]:             # A36
            return enter(j)
    return out("expired", k + WAIT)
