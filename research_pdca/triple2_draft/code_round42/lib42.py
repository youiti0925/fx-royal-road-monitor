"""round42 の土台。big_wave/code と code_round40 を読むだけで使う(書き換えない)。
ドル円だけ。2022-01-01 から 2025-07-01 の前まで(読む時に切る)。成績と、判断より後の値動きは計算しない。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "round42"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/r42")
SCR.mkdir(parents=True, exist_ok=True)
os.environ["R40_SCR"] = str(SCR)
sys.path.insert(0, str(ROOT / "code_round40"))
sys.path.insert(0, str(HERE))

import lib40 as B
from lib40 import F, L, Q, Rc, np, pd
import gen40 as N
import tab40 as T
from common import mirror, pivot_flags, push_pivot

HALF = F.SAME                                              # ATR×0.5(資料 K34)


def bars(end=None):
    B.use_pair("USDJPY")
    P = F.Params(end)
    b = F.load_bars(P)
    assert b["M1"].t.min() >= B.FIRST and b["M1"].t.max() < B.LAST
    return P, b


class View:
    """1つの足と向きを、買いの向きにそろえて見る。"""

    def __init__(self, b, tf, sign, k=3):
        d = b[tf] if sign > 0 else mirror(b[tf])
        self.tf, self.sign, self.k = tf, sign, k
        self.o, self.h, self.l, self.c, self.a = (d[x].values for x in ("o", "h", "l", "c", "atr"))
        self.end = b[tf].end.values
        hi, lo = pivot_flags(self.h, self.l, k)
        self.sh, self.sl = np.nonzero(hi)[0], np.nonzero(lo)[0]
        self.h4end, self.h4atr = b["H4"].end.values, b["H4"].atr.values

    def at(self, when):
        i = int(np.searchsorted(self.end, np.datetime64(pd.Timestamp(when))))
        assert self.end[i] == np.datetime64(pd.Timestamp(when)), (self.tf, when)
        return i

    def lows(self, x, y):
        """x と y の間(両端は入れない)の、y までに分かる谷。"""
        return self.sl[(self.sl > x) & (self.sl < y)]


def geometry(V, pts, necks, brk, i):
    """pts=[左, (真ん中), 右] necks=[首の点]。どちらも買いの向き。i=判断の足。i より後は見ない。"""
    assert max(pts + necks + [brk]) <= i
    l, h, a = V.l, V.h, V.a
    A = min(pts, key=lambda q: l[q])
    if len(necks) == 2:
        x0, x1 = necks
        m = (h[x1] - h[x0]) / (x1 - x0)
        line = lambda q: h[x0] + m * (q - x0)
    else:
        m, line = 0.0, lambda q: h[necks[0]]
    height = line(A) - l[A]
    j = int(np.searchsorted(V.h4end, V.end[i], side="right")) - 1
    size = max(h[n] for n in necks) - l[A]                 # 線の引き方によらない高さ(一番高い首の点から)
    p, q, width = pts[0], pts[-1], brk - pts[0]
    before = h[max(0, p - width):p]
    g = dict(tf=V.tf, points=len(pts), size_銭=round(100 * size, 1), size_atr=size / a[i], size_atr4=size / V.h4atr[j] if j >= 0 else np.nan,
             height_銭=round(100 * height, 1), bars_first_to_break=width, bars_min_leg=min(np.diff(pts)), bars_max_leg=max(np.diff(pts)),
             hours_first_to_break=(V.end[brk] - V.end[p]) / np.timedelta64(1, "h"),
             lead_over_size=(before.max() - l[p]) / size if len(before) else np.nan,
             neck_slope_over_size=0.0 if len(necks) < 2 else (h[necks[1]] - h[necks[0]]) / size,
             decision_above_neck_atr=(V.c[i] - line(i)) / a[i], decision_above_flat_neck_atr=(V.c[i] - max(h[n] for n in necks)) / a[i],
             bars_break_to_decision=i - brk)
    if len(pts) == 3 and A == pts[1]:
        g.update(left_above_head=(l[p] - l[A]) / size, right_above_head=(l[q] - l[A]) / size, shoulder_diff=abs(l[p] - l[q]) / size,
                 leg_ratio=max(np.diff(pts)) / max(1, min(np.diff(pts))))
        if len(necks) == 2:
            g.update(left_own_depth=(h[necks[0]] - l[p]) / size, right_own_depth=(h[necks[1]] - l[q]) / size)
        right = V.lows(A, q)
        right = right[l[right] - l[A] > HALF * a[A]]
        deep = [int(x) for x in right if l[x] < l[q]]
        g["skipped_deeper_right"] = len(deep)
        left = V.lows(p, A)
        g["skipped_left"] = int((l[left] - l[A] > HALF * a[A]).sum())
        ok = lambda s, e, n: l[n] <= l[s:e + 1].min() + 1e-9
        if len(necks) == 2:
            g["points_true"] = bool(ok(p, necks[0], p) and ok(necks[0], necks[1], A) and ok(necks[1], brk, q))
        g["lower_than_shoulder_after"] = bool(l[q + 1:brk + 1].min() < l[q]) if brk > q else False
        if deep:                                           # 飛ばした谷の一番深い物と、その後の戻り(形の高さで割る)
            s = min(deep, key=lambda x: l[x])
            back = h[s:q + 1].max() - l[s]
            down = h[A:s + 1].max() - l[s]
            g.update(skipped_i=s, skipped_swing=min(back, down) / size, skipped_beyond_atr=(l[q] - l[s]) / a[i])
    between = V.lows(pts[0], q)
    g["unmarked_lows"] = int(len([x for x in between if x not in pts]))
    return g


def two_necks(V, p, A, q):
    """p-A と A-q の間の、確定した一番高い山(無ければ -1)。"""
    out = []
    for x, y in ((p, A), (A, q)):
        s = V.sh[(V.sh > x) & (V.sh < y)]
        out.append(int(s[np.argmax(V.h[s])]) if len(s) else -1)
    return out
