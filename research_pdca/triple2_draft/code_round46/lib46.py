"""round46: 形の名前と中身が合わない2つ(A 首の点が反対の肩の外 / B 首が2つの底の間の一番高い所でない)を外して数え直す。
round44 の一時ファイル(pkl・足のキャッシュ)は読むだけ。どの値も判断の足まで。勝ち負けや、利確・損切りに届いたかは計算しない。"""
import ast
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "round46"
sys.path.insert(0, str(ROOT / "code_round44"))
import lib44 as M
from lib44 import G, L, np, pd
from common import mirror, pivot_flags
import sel44 as S
import tab41 as T

assert M.CUR == "USDJPY"
LAD = M.LADDERS
NAME = {n: G.PAIRS[n] for n in LAD}
_side = {}


def side(bars, name, sg):
    """入る足を買いの向きにそろえた配列。"""
    tf = L.B.LADDERS[name][1]
    if (id(bars), tf, sg) not in _side:
        d = bars[tf] if sg > 0 else mirror(bars[tf])
        h, l, c, a = (np.asarray(d[x], float) for x in ("h", "l", "c", "atr"))
        hi, lo = pivot_flags(h, l, 3)
        _side[id(bars), tf, sg] = dict(h=h, l=l, c=c, a=a, sh=np.nonzero(hi)[0], sl=np.nonzero(lo)[0], end=bars[tf].end.values)
    return _side[id(bars), tf, sg]


def hs_points(D, e5, A, t):
    """lib44.hs_scan の1件分(形の点だけ)。無ければ None。"""
    h, l, a, sh, sl = D["h"], D["l"], D["a"], D["sh"], D["sl"]
    last = t - 3
    if last < A:
        return None
    lows = sl[np.searchsorted(sl, e5 + 1):np.searchsorted(sl, last, side="right")]
    if len(lows) < 2:
        return None
    near = lows[l[lows] - l[A] <= M.SAME * a[A]]
    c0, c1 = (min(A, near[0]), max(A, near[-1])) if len(near) else (A, A)
    if c1 - c0 >= M.GAP:
        return None
    two = M.shoulders(l, sh, sl, e5, c0, c1, last)
    if two is None or two[1] - two[0] < M.GAP:
        return None
    p1, p2 = two
    hs = sh[np.searchsorted(sh, p1 + 1):np.searchsorted(sh, p2)]
    x, y = hs[hs < c0], hs[hs > c1]
    if not len(x) or not len(y):
        return None
    n1, n2 = int(x[np.argmax(h[x])]), int(y[np.argmax(h[y])])
    if not (h[n1] > l[p1] and h[n2] > l[p2]):
        return None
    return p1, n1, n2, p2


def neck_ok_A(h, l, p1, n1, n2, p2):
    """A: 首の2点が、両方の肩より上(買いの向き)。"""
    return bool(min(h[n1], h[n2]) > max(l[p1], l[p2]))


def marks(d, D_of):
    """行ごとの印。bad_a: 三尊の首が反対の肩の外。unshape: 三尊の形でなくなった1点の線の行。
    bad_b: 二番底・3回の印の間に首より高い所がある。b_close: そこで終値が首+ATR×0.3 を超えていた。"""
    out = []
    for r in d.to_dict("records"):
        sg = 1 if r["side"] == "long" else -1
        D = D_of(sg)
        h, l, c, a = D["h"], D["l"], D["c"], D["a"]
        m = dict(bad_a=False, unshape=False, bad_b=False, b_close=False, b_closeany=False, b_excess_atr=0.0)
        pts = [int(p[2]) for p in r["pattern_points"]]
        if r["form"] == "HS":
            p1, n1, _, n2, p2 = pts
            m["bad_a"] = not neck_ok_A(h, l, p1, n1, n2, p2)
        if r["form"] in ("C2", "C3"):
            if r["hs_shaped"]:
                t = r["i"] - 1 if r["etype"] == "抜け" else int(r["break_i"])
                q = hs_points(D, r["end_i"], r["low_i"], t)
                assert q is not None, ("hs_shaped の形が作り直せない", r["time"])
                m["unshape"] = not neck_ok_A(h, l, *q)
            if r["form"] == "C3":
                first, neck, lastp = pts[0], pts[1], pts[-1]
            else:
                first, neck, lastp = (pts[0], pts[1], pts[2]) if len(pts) == 3 else (None, pts[0], pts[1])
            if first is not None:
                top = h[first:lastp + 1].max()
                if top > h[neck] + 1e-9:
                    x = np.arange(first, lastp + 1)
                    x = x[x != neck]
                    m.update(bad_b=True, b_close=bool((c[x] > h[neck] + M.BRK * a[x]).any()),
                             b_closeany=bool((c[x] > h[neck]).any()), b_excess_atr=round(float((top - h[neck]) / a[r["i"]]), 2))
        out.append(m)
    return pd.DataFrame(out, index=d.index)


def apply_fix(d, A=False, B=None, col="bad_b"):
    """B = None / "demote"(二番底の根拠にしない) / "drop"(その行を使わない)。col: bad_b=首より高い足がある / b_close=そこで終値が首を抜けていた。
    sel44.run の前に掛ける。"""
    if not len(d):
        return d
    d = d.copy()
    if A:
        d = d[~d.bad_a]
        d.loc[d.unshape, "hs_shaped"] = False
    if B == "drop":
        d = d[~d[col]]
    elif B == "demote":
        d.loc[d[col], "axis_b_new"] = False
        cut = d[col] & (d.form == "C2")
        d.loc[cut, "pattern_points"] = d.loc[cut, "pattern_points"].map(lambda p: p[1:])
    return d


def raw_marked(bars, name, folder=None):
    d = S.load("USDJPY", name, "whole", folder=folder)
    return d.join(marks(d, lambda sg: side(bars, name, sg))) if len(d) else d


# tab44.py の数え方の関数だけを読む(tab44 を import すると前の回の表を書き直すので、しない)
def _tab44():
    src = (ROOT / "code_round44/tab44.py").read_text(encoding="utf-8")
    ns = dict(np=np, pd=pd, T=T, per=T.per, DAYLIST=sorted(d for d, c in T.per.items() if c >= 600))
    ns["DAYS"] = len(ns["DAYLIST"])
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name in ("spaced_rows", "chain_rows", "med", "stats"):
            exec(compile(ast.Module([node], []), "tab44", "exec"), ns)
    return ns


TAB = _tab44()
