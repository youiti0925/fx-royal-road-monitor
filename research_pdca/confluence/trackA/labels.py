"""Path labels: 3 shapes x 2 sides, plus entry one further minute late."""
import numpy as np
from numba import njit
import cload as C
from feats import atr_d1_at

SHAPES = {'S10': 1.0, 'S15': 1.5, 'S07': 0.7}
TARGETS = np.array([1.0, 1.5, 0.7])
REASONS = {0: 'stop', 1: 'target', 2: 'time', 3: 'gap'}


@njit(cache=False)
def _walk(t, o, h, l, c, i0, T, side, entry, U, tg):
    """Exit side arrays (bid for long, ask for short)."""
    stop = entry - side * U
    tgt = entry + side * tg * U
    n = len(t)
    i = i0
    while i < n and t[i] < T:
        if side > 0:
            if l[i] <= stop:
                return min(stop, o[i]), i, 0
            if h[i] >= tgt:
                return tgt, i, 1
        else:
            if h[i] >= stop:
                return max(stop, o[i]), i, 0
            if l[i] <= tgt:
                return tgt, i, 1
        i += 1
    if i < n and t[i] - T <= 60:
        return o[i], i, 2
    return c[i - 1], i - 1, 3


@njit(cache=False)
def _run(t, bo, bh, bl, bc, ao, ah, al, ac, slot, U, TNY, targets, pip, delay, pips, ext, reason, sp_in, sp_out):
    n = len(t)
    for k in range(len(slot)):
        ts = slot[k]
        if not (U[k] > 0):
            continue
        i = np.searchsorted(t, ts + 1 + delay)
        if i >= n or t[i] > ts + 5 + delay:
            continue
        T = min(t[i] + 480, TNY[k])
        for s in range(2):
            side = 1 if s == 0 else -1
            entry = ao[i] if side > 0 else bo[i]
            for q in range(3):
                if side > 0:
                    px, j, r = _walk(t, bo, bh, bl, bc, i, T, side, entry, U[k], targets[q])
                else:
                    px, j, r = _walk(t, ao, ah, al, ac, i, T, side, entry, U[k], targets[q])
                pips[k, s, q] = side * (px - entry) / pip
                ext[k, s, q] = t[j]
                reason[k, s, q] = r
                sp_out[k, s, q] = (ao[j] - bo[j]) / pip
            sp_in[k, s] = (ao[i] - bo[i]) / pip


def labels(m1, pair, slot, mid=False):
    pip = C.pip(pair)
    t = m1['t']
    U = 0.25 * atr_d1_at(m1, slot)
    # 20 of the previous 30 M1 bars
    cnt = np.searchsorted(t, slot - 1, 'right') - np.searchsorted(t, slot - 30, 'left')
    U = np.where(cnt >= 20, U, np.nan)
    day = slot // 1440
    base = day * 1440 + 16 * 60 + 30
    TNY = base - C.offset_min(base + 300, 'America/New_York')
    arr = [m1[c] for c in C.COLS]
    if mid:
        m = [(m1['b' + x] + m1['a' + x]) / 2 for x in 'ohlc']
        arr = m + m
    out = {}
    for delay, suf in ((0, ''), (1, '_d1')):
        n = len(slot)
        pips = np.full((n, 2, 3), np.nan)
        ext = np.zeros((n, 2, 3), np.int64)
        reason = np.zeros((n, 2, 3), np.int8)
        sp_in = np.full((n, 2), np.nan)
        sp_out = np.full((n, 2, 3), np.nan)
        _run(t, *arr, slot, U, TNY, TARGETS, pip, delay, pips, ext, reason, sp_in, sp_out)
        out['pips' + suf] = pips
        if not suf:
            out.update(exit=ext, reason=reason, sp_in=sp_in, sp_out=sp_out)
    out['U'] = U / pip
    assert out['exit'].max() < C.LOCK
    return out
