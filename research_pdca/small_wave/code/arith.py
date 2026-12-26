"""成績の計算の部品。値段は読まない(渡された配列だけで計算する)。本物の値段で呼ぶのは report.py だけで、門を通ってから。
test_arith.py は作り物の足だけで確かめる。"""
import math

import numpy as np

import values as V


def resolve(bars, side, decided, entry, stop, target, spread, extra):  # K52
    """判断の時より後の1分足で、損切りと利確のどちらに先に届くか。
    bars: dict(t, bo, bh, bl, ao, ah, al)(bid と ask の始値・高値・安値)。買いは bid で出る、売りは ask で出る。
    entry は判断の足の bid の終値。spread は判断の時の売値と買値の差(値段)。extra は上乗せの費用(値段)。
    戻り値: (結果, 出た時刻, 費用込みの損益÷損切り幅)。同じ1分足で両方なら B07。足の始値が損切りを飛び越えたら始値で出る。"""
    start = int(np.searchsorted(bars["t"], np.datetime64(decided), side="left"))
    long = side == "long"
    o, h, l = ((bars["bo"], bars["bh"], bars["bl"]) if long else (bars["ao"], bars["ah"], bars["al"]))
    o, h, l = o[start:], h[start:], l[start:]
    hit_stop = l <= stop if long else h >= stop
    hit_goal = h >= target if long else l <= target
    first = lambda x: int(np.argmax(x)) if x.any() else len(x)
    i, k = first(hit_stop), first(hit_goal)
    if i == k == len(o):
        return "open", None, None
    loss_first = i < k or (i == k and V.text("B07") == "loss")
    at = i if loss_first else k
    if loss_first:
        price = min(o[at], stop) if long else max(o[at], stop)
    else:
        price = target
    paid = entry + spread if long else entry
    gain = (price - paid) if long else (paid - price)
    risk = abs(entry - stop)
    return ("loss" if loss_first else "win"), bars["t"][start + at], float((gain - extra) / risk)


def breakeven(side, entry, stop, target, spread, extra):  # K65
    """この入りで、損益がゼロになる勝率(費用込み)。"""
    paid = entry + spread if side == "long" else entry
    sign = 1 if side == "long" else -1
    lose = sign * (paid - stop) + extra
    win = sign * (target - paid) - extra
    return 1.0 if win <= 0 else float(lose / (lose + win))


def wilson(wins, n):
    """勝率の95%の幅(ウィルソン)。"""
    if not n:
        return (float("nan"), float("nan"))
    z = V.num("B06")
    p = wins / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (mid - half, mid + half)


def needed(p, half_width):
    """勝率 p の時に、95%の幅を ±half_width にするのに要る回数(正規近似)。"""
    z = V.num("B06")
    return math.ceil(z * z * p * (1 - p) / half_width ** 2 - 1e-9)


def one_at_a_time(entered, exited):
    """持っている間は次を入らない数え方。entered は時刻順。exited の None は期間の終わりまで持つ。戻り値: 数えるか。"""
    keep, free = [], None
    held = False
    for t_in, t_out in zip(entered, exited):
        ok = not held or (free is not None and t_in >= free)
        keep.append(ok)
        if ok:
            held, free = True, t_out
    return keep


def fake_line_entry(rng, bars, side, level, low_i):
    """本物の線(首)を ATR×B03 ずらした線を、同じ押しの底の後 B04 本の内で最初に終値で抜けた足の番号。無ければ None。
    bars: dict(c, atr)(入る足)。"""
    lo, hi = V.nums("B03")
    c, atr = bars["c"], bars["atr"]
    sign = 1 if side == "long" else -1
    line = level + rng.choice((-1, 1)) * rng.uniform(lo, hi) * atr[low_i]
    a, b = low_i + 1, min(len(c), low_i + 1 + V.whole("B04"))
    over = np.nonzero(sign * (c[a:b] - line) >= V.num("A17") * atr[a:b])[0]
    return a + int(over[0]) if len(over) else None


def random_bar(rng, months, month, allowed):
    """同じ暦の月の入る足を1本引く。allowed は入れてよい足(発表の前後ではない、など)。"""
    pool = np.nonzero((months == month) & allowed)[0]
    return int(rng.choice(pool)) if len(pool) else None
