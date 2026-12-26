"""線: 斜めの線(所有者の決まり)、水平の線の4つのふるい、レジサポ転換の線。
買いの向きの座標で書く(売りは値段の符号を反対にした足を渡す)。渡す d は判断の時までに閉じた4時間足だけ。
線は記録と絵に使う。どれも、入る・見送るをここでは決めない。"""
import numpy as np

from common import pivot_flags
import values as V

PERIOD = V.whole("N01", r"(\d+)本")
K = V.whole("N02", r"左右(\d+)本")
APART = V.whole("N03", r"(\d+)本以上")
TOUCHES = V.whole("N04", r"(\d+)回以上")
TOL = V.num("N05", r"ATR×([\d.]+)")
SAME = V.num("N06", r"ATR×([\d.]+)")
STRONG_TOUCH = V.whole("N07", r"(\d+)点以上")
WEAK_BREAKS = V.whole("N08", r"(\d+)回以上")
ROUND_STEP, ROUND_NEAR = V.num("N09", r"(\d+)円ごと"), V.num("N09", r"ATR×([\d.]+)")
FLIP_BREAK = V.num("N10", r"ATR×([\d.]+)")


def goes_on(o, c, j, down=False):  # CORE K28
    """足 j の次の足が、抜けた向きの色で、足 j の終値より先で閉じたか。次の足が無ければ False。"""
    k = -1 if down else 1
    return bool(j + 1 < len(c) and k * c[j + 1] > k * c[j] and k * c[j + 1] > k * o[j + 1])


def valid_breaks(o, c, idx, down=False, on=True):  # CORE K28
    """終値が線を越えた足 idx のうち、抜けと数える足(次の足が続いた物だけ)。on=False は全部(前の作り)。"""
    return [int(j) for j in idx if goes_on(o, c, int(j), down)] if on else idx


def broken_now(d, level, start, width, need_next):  # CORE K28, K23
    """支えの線(level: 値段か配列)が今も割れたままか。終値で ATR×width 以上下へ抜けたら割れた、上へ抜け直したら戻った。
    need_next の時は、次の足が続いた抜けだけ。d は判断の時までに閉じた足だけ。"""
    o, c, a = d.o.values, d.c.values, d.atr.values
    y = np.broadcast_to(level, len(c))
    state = 0
    for j in range(start, len(c)):
        for k, out in ((-1, c[j] < y[j] - width * a[j]), (1, c[j] > y[j] + width * a[j])):
            if out and (not need_next or goes_on(o, c, j, down=k < 0)):
                state = k
    return state == -1


def swings(d):
    """右に K 本そろった山と谷の足の番号。"""
    hi, lo = pivot_flags(d.h.values, d.l.values, K)
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def candidates(d, role):  # CORE K17
    """CORE K17: 所有者の決まりの斜めの線。始点は期間の一番安い(高い)足。2点は APART 本以上離れ、
    端の2点を数えないタッチが TOUCHES 回以上(タッチ = 同じ側の山谷が線から ATR×TOL 以内)。
    role: "support"(安値を結ぶ) / "resistance"(高値を結ぶ)。"""
    n = len(d)
    first = max(0, n - PERIOD)
    price = d.l.values if role == "support" else d.h.values
    hs, ls = swings(d)
    piv = ls if role == "support" else hs
    piv = piv[piv >= first]
    seg = price[first:n]
    anchor = first + int(np.argmin(seg) if role == "support" else np.argmax(seg))
    tol = TOL * d.atr.values[n - 1]
    out = []
    for b in piv[piv >= anchor + APART]:
        slope = (price[b] - price[anchor]) / (b - anchor)
        touches = [int(j) for j in piv if j > anchor and j != b and abs(price[j] - (price[anchor] + slope * (j - anchor))) <= tol]
        if len(touches) >= TOUCHES:
            out.append(dict(role=role, a=anchor, b=int(b), ya=float(price[anchor]), slope=float(slope), touches=touches))
    return out


def select(cands):  # CORE K18
    """CORE K18: 同じ期間に何本も引ける時は、傾きが一番急な1本だけ(始点は一番端の足で全部同じ)。"""
    return max(cands, key=lambda x: (abs(x["slope"]), -x["b"])) if cands else None


def at(line, i):
    return line["ya"] + line["slope"] * (i - line["a"])


def crosses_body(d, line):
    """線が、始点より後の足の実体を横切るか(印だけ。外すかは所有者が未決)。"""
    o, c = d.o.values[line["a"] + 1:], d.c.values[line["a"] + 1:]
    y = at(line, np.arange(line["a"] + 1, len(d)))
    return bool(((np.minimum(o, c) < y) & (y < np.maximum(o, c))).any())


def slanted(d):  # CORE K20
    """CORE K20: 所有者の決まりだけの本数と、残した本数を並べる。落とすのは K18 の「一番急な1本」以外だけ。"""
    out = {}
    for role in ("support", "resistance"):
        cands = candidates(d, role)
        best = select(cands)
        if best is not None:
            best["body"] = crosses_body(d, best)
        out[role] = dict(all=cands, final=best, by_owner_rule=len(cands), kept=int(best is not None),
                         lost=[(x["a"], x["b"]) for x in cands if x is not best])
    return out


def four_filters(d, daily_prices, level):  # CORE K23
    """CORE K23: 水平の線の4つの答え(上の足で引けるか・タッチ・キリ番・ブレイク回数)。
    ふるい落とすのには使わず、記録だけ(強弱か必須かは所有者が未決)。"""
    a = d.atr.values[-1]
    hs, ls = swings(d)
    first = max(0, len(d) - PERIOD)
    prices = np.r_[d.h.values[hs[hs >= first]], d.l.values[ls[ls >= first]]]
    touches = int((np.abs(prices - level) <= SAME * a).sum())
    side = np.sign(d.c.values[first:] - level)
    side = side[side != 0]
    breaks = int((np.diff(side) != 0).sum())
    nearest_round = np.round(level / ROUND_STEP) * ROUND_STEP
    return dict(higher=bool(any(abs(p - level) <= SAME * a for p in daily_prices)), touches=touches,
                strong=touches >= STRONG_TOUCH, round=bool(abs(level - nearest_round) <= ROUND_NEAR * a),
                breaks=breaks, worn=breaks >= WEAK_BREAKS)


def flip_lines(d):  # CORE K36
    """CORE K36: 昔の天井が床に変わった線。①2回抑えられる(同じ高さの山2つ、間の終値は超えない)
    ②強く突破(終値が帯の上へ ATR×FLIP_BREAK 以上) ③後の足が帯に触れて、帯の上で閉じる(反対の役目)。
    その後、終値が帯の下へ戻った線は使わない。3つの時点の足の番号を返す。"""
    n = len(d)
    l, h, c, atr = d.l.values, d.h.values, d.c.values, d.atr.values
    hs = swings(d)[0]
    hs = hs[hs >= max(0, n - PERIOD)]
    out = []
    for x, a in enumerate(hs):
        for b in hs[x + 1:]:
            ref = atr[min(b + K, n - 1)]
            if not abs(h[a] - h[b]) <= SAME * ref:
                continue
            zlo, zhi = min(h[a], h[b]), max(h[a], h[b])
            if (c[a:b + 1] > zhi).any():
                continue
            broke = np.nonzero(c[b + 1:n] >= zhi + FLIP_BREAK * atr[b + 1:n])[0]
            if not len(broke):
                continue
            m = b + 1 + int(broke[0])
            if (c[m + 1:n] < zlo).any():
                continue
            react = np.nonzero((l[m + 1:n] <= zhi + SAME * atr[m + 1:n]) & (l[m + 1:n] >= zlo - SAME * atr[m + 1:n])
                               & (c[m + 1:n] > zhi))[0]
            if len(react):
                out.append(dict(lo=float(zlo), hi=float(zhi), a=int(a), b=int(b), m=int(m), r=int(m + 1 + react[0])))
    return out
