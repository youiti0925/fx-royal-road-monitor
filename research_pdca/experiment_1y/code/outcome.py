"""実験(M230)だけの勝ち負け。王道の本番の検証ではない。study_gate は通していない。
期間 2022-02-11 〜 2023-01-31、USDJPY だけ。決まりは ../PLAN.md。期間の外の行と足は使わない。"""
import numpy as np
import pandas as pd

START = pd.Timestamp("2022-02-11")
END = pd.Timestamp("2023-02-01")      # この時刻より前だけ
PIP = 0.01


class WindowError(ValueError):
    pass


def check_bars(t):
    if len(t) and t.max() >= np.datetime64(END):
        raise WindowError("bars after the window")


def walk(t, o, h, l, side, when, stop, target):
    """1分足 (t は足の始まり) を when から順に見る。戻り値 dict(result, exit_time, gap)。"""
    when = pd.Timestamp(when)
    if not START <= when < END:
        raise WindowError(f"entry outside the window: {when}")
    check_bars(t)
    s = {"long": 1, "short": -1}[side]
    i = int(np.searchsorted(t, np.datetime64(when)))
    hit_stop = l[i:] <= stop if s > 0 else h[i:] >= stop
    hit_target = h[i:] >= target if s > 0 else l[i:] <= target
    any_hit = hit_stop | hit_target
    if not any_hit.any():
        return dict(result="open", exit_time=pd.NaT, gap=0, same_bar=0)
    k = int(np.argmax(any_hit))
    loss = bool(hit_stop[k])
    gap = int(loss and s * (o[i + k] - stop) < 0)
    return dict(result="loss" if loss else "win", exit_time=pd.Timestamp(t[i + k]) + pd.Timedelta("1min"),
                gap=gap, same_bar=int(hit_stop[k] and hit_target[k]))


def score(result, side, entry, stop, target, cost):
    """(pips, R)。open は (nan, nan)。"""
    if result == "open":
        return np.nan, np.nan
    s = 1 if side == "long" else -1
    out = target if result == "win" else stop
    pips = s * (out - entry) / PIP - cost
    return pips, pips / (s * (entry - stop) / PIP)


def wilson(wins, n, z=1.959964):
    if not n:
        return np.nan, np.nan
    p = wins / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def losing_run(results):
    best = run = 0
    for r in results:
        if r == "open":
            continue
        run = run + 1 if r == "loss" else 0
        best = max(best, run)
    return best
