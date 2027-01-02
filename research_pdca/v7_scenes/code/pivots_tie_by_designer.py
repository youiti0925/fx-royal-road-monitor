"""実験・観測専用 / READY通知不可 / 売買未使用。決め 92:同じ値段の足が並んで、どの足も山(谷)にならない時は、後の方の足を山(谷)とする(F838)。
read.pivots は左を「より高い」、右を「以上」で見るので、後の足は左の同じ値段で落ち、先の足はもっと左の高い足で落ちる事がある。勝ち負けは読まない。"""
import numpy as np
import pandas as pd


def old_side(a, k):
    """今の read.pivots の 1 時間足より上の足の決まり(左は より高い・右は 以上)。"""
    s = pd.Series(np.asarray(a, float))
    left = s.rolling(k).max().shift(1).values; right = s[::-1].rolling(k).max().shift(1).values[::-1]; v = s.values
    return set(map(int, np.flatnonzero((v > left) & (v >= right))))


def side(a, k):
    """決め 92 を足した山の番号。谷は −a を渡す。左右 k 本がそろう足だけ。"""
    v = np.asarray(a, float); S = old_side(v, k); out = set(S)
    for j in range(k, len(v) - k):
        L, R = v[j - k:j].max(), v[j + 1:j + k + 1].max()
        if j not in S and v[j] == L and v[j] >= R and not any(q in S and v[q] == v[j] for q in range(j - k, j + k + 1)): out.add(j)
    return out


# K25 K27 K57(この下の関数がこの項目を決める所か部品)
def pivots(d, tf, read):
    """(山, 谷)。5 分足・15 分足は今のまま(同じ値段は両方)。"""
    if tf in ("M15", "M5"): return read.pivots(d, tf)
    k = read.WING[tf]; _, h, l, _ = d.arr[tf]
    return side(h, k), side(-np.asarray(l, float), k)
