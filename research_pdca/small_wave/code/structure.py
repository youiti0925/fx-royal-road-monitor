"""山と谷、向き、波。どの値も、その足までのデータだけで決まる。買いの向きにそろえた配列も同じ関数を使う。"""
import numpy as np

import values as V


def mirror(d):
    """売りは値段の符号を反対にして、買いと同じ決まりを当てる(A13)。"""
    m = d.copy()
    m["o"], m["h"], m["l"], m["c"] = -d.o, -d.l, -d.h, -d.c
    return m


def pivot_flags(h, l, k):  # K13
    """(hi, lo): 位置 c が山(谷)なら True。使えるのは c+k の足が確定してから。同じ高さは先の足。"""
    n = len(h)
    hi, lo = np.ones(n, bool), np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return hi, lo


def pivots(h, l, k):
    hi, lo = pivot_flags(h, l, k)
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def push_pivot(seq, kind, idx, price):
    """山と谷を交互にする。同じ種類が続いたら端の物を残す。変わったら True。"""
    if seq and seq[-1][0] == kind:
        better = price > seq[-1][2] if kind == "H" else price < seq[-1][2]
        if not better:
            return False
        seq[-1] = (kind, idx, price)
    else:
        seq.append((kind, idx, price))
    return True


def low_first(d, m1, k):
    """山でも谷でもある足のうち、1分足で安値が先に付いた足。"""
    hi, lo = pivot_flags(d.h.values, d.l.values, k)
    t1 = m1.t.values
    out = set()
    for j in np.nonzero(hi & lo)[0]:
        a, b = np.searchsorted(t1, [d.t.values[j], d.end.values[j]])
        if b <= a:
            continue
        g = m1.iloc[a:b]
        ih, il = int(np.argmax(g.h.values)), int(np.argmin(g.l.values))
        if il < ih or (il == ih and g.c.values[il] >= g.o.values[il]):
            out.add(int(j))
    return out


def _confirmed(seq, j, hi, lo, h, l, lowfirst):
    todo = [("H", hi, h), ("L", lo, l)]
    if j in lowfirst:
        todo.reverse()
    changed = False
    for kind, flag, price in todo:
        if flag[j]:
            changed |= push_pivot(seq, kind, j, price[j])
    return changed


def push_states(d, k, lowfirst=frozenset()):  # K14
    """向き: 押し安値(戻り高値)を「終値」で割るまで同じ(所有者 M166)。戻り値: 向き、その向きの端の足。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l, k)
    seq, st, ext = [], "unknown", -1
    out, exts = [], np.full(len(d), -1)
    for i in range(len(d)):
        if i - k >= 0:
            _confirmed(seq, i - k, hi, lo, h, l, lowfirst)
        last = seq[-200:]
        highs = [p[1] for p in last if p[0] == "H"]
        lows = [p[1] for p in last if p[0] == "L"]
        if st == "unknown":
            up = highs and c[i] > h[highs[-1]]
            dn = lows and c[i] < l[lows[-1]]
            if up or dn:
                st, ext = ("up" if up else "down"), i
        elif st == "up":
            if h[i] > h[ext]:
                ext = i
            p = next((x for x in reversed(lows) if x < ext), None)
            if p is not None and c[i] < l[p]:
                st, ext = "down", ext + int(np.argmin(l[ext:i + 1]))
        else:
            if l[i] < l[ext]:
                ext = i
            p = next((x for x in reversed(highs) if x < ext), None)
            if p is not None and c[i] > h[p]:
                st, ext = "up", ext + int(np.argmax(h[ext:i + 1]))
        out.append(st)
        if st != "unknown":
            exts[i] = ext
    return np.array(out), exts


def _last_stepped(seq, kind, sign):
    prices = [p[2] for p in seq[-24:] if p[0] == kind]
    for n in range(len(prices) - 1, 0, -1):
        if sign * (prices[n] - prices[n - 1]) > 0:
            return prices[n]
    return None


def dow_states(d, k):
    """日足・週足の向き(山2つ・谷2つ+直近の段の終値割れで反対)と、その時までの山谷。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l, k)
    seq, states, snaps = [], [], []
    override, snap = None, ()
    for i in range(len(d)):
        if i - k >= 0 and _confirmed(seq, i - k, hi, lo, h, l, ()):
            snap = tuple(seq[-200:])
        highs = [p[2] for p in seq[-6:] if p[0] == "H"][-2:]
        lows = [p[2] for p in seq[-6:] if p[0] == "L"][-2:]
        if len(highs) < 2 or len(lows) < 2:
            base = "unknown"
        elif highs[1] > highs[0] and lows[1] > lows[0]:
            base = "up"
        elif highs[1] < highs[0] and lows[1] < lows[0]:
            base = "down"
        else:
            base = "range"
        if override == base:
            override = None
        cur = override or base
        if cur == "up" and i > 0:
            level = _last_stepped(seq, "L", +1)
            if level is not None and c[i] < level <= c[i - 1]:
                override = "down"
        elif cur == "down" and i > 0:
            level = _last_stepped(seq, "H", -1)
            if level is not None and c[i] > level >= c[i - 1]:
                override = "up"
        if override == base:
            override = None
        states.append(override or base)
        snaps.append(snap)
    return np.array(states), snaps


# ---------------------------------------------------------------- 波
def start_index(low, e):
    """端の足 e から数えて A14 本の中の一番安い足(波の始まり)。"""
    first = max(0, e - V.whole("A14") + 1)
    return first + int(np.argmin(low[first:e + 1]))


def held_end(h, l, c, state_up, ext):
    """波の端の足(買いの向き)。一度上げの向きになったら、終値が A15 を超えて戻るまで波を持ち続ける(所有者 M176)。"""
    die = V.num("A15")
    out = np.full(len(c), -1)
    e = -1
    for j in range(len(c)):
        up = bool(state_up[j])
        x = int(ext[j])
        if e < 0:
            e = x if up else -1
        else:
            k = e + 1 + int(np.argmax(h[e + 1:j + 1])) if j > e else e
            if h[k] > h[e]:
                e = k
        if e >= 0:
            start = l[start_index(l, e)]
            if (c[e + 1:j + 1] < h[e] - die * (h[e] - start)).any():
                e = x if (up and x != e) else -1
        out[j] = e
    return out


class Wave:
    """波の足と入る足の配列(買いの向き)から、入る足 t ごとの波と押し。"""

    def __init__(self, wd, state_up, ext, times, tend, h, l):
        self.H, self.Lw, self.C = wd.h.values, wd.l.values, wd.c.values
        self.die = V.num("A15")
        self.held = held_end(self.H, self.Lw, self.C, state_up, ext)
        self.h, self.l = h, l
        self.a = np.searchsorted(times, wd.t.values)                 # 波の足 k の中の入る足 [a[k], b[k])
        self.b = np.searchsorted(times, wd.end.values)
        self.j = np.searchsorted(wd.end.values, tend, side="right") - 1
        self.cache = {}

    def fix(self, j, i0, tail):
        """端 = 始まりから判断の時までの本当の一番端。端が動いたら始まりを取り直す。終値が A15 を超えていたら None。"""
        key = (j, i0, tail)
        if key in self.cache:
            return self.cache[key]
        H, L = self.H, self.Lw
        for _ in range(20):
            k = i0 + int(np.argmax(H[i0:j + 1]))
            e4, end = k, H[k]
            if tail > end:
                e4, end = j + 1, tail
            n0 = start_index(L, min(e4, j))
            if n0 == i0:
                break
            i0 = n0
        else:
            raise AssertionError("波の始まりが決まらない")
        out = None if (self.C[e4 + 1:j + 1] < end - self.die * (end - L[i0])).any() else (i0, e4, end, L[i0])
        self.cache[key] = out
        return out

    def walk(self):
        """(t, i0, 始まりの入る足, 端の入る足, 押しの底の入る足, 戻しの割合, 始まり, 端)。
        戻しの割合は始まり→端(上げは安値→高値、下げは上下を逆にした配列なので高値→安値)。"""  # K31
        h, l = self.h, self.l
        entry_lo, entry_hi = {}, {}
        prevj, partial, s, b0, key, Lx = -2, -np.inf, 0, None, None, -1
        tail_i = -1
        for t in range(1, len(h)):
            j = int(self.j[t])
            if j != prevj:
                prevj = j
                if j < 0 or self.held[j] < 0:
                    b0 = None
                else:
                    b0 = start_index(self.Lw, int(self.held[j]))
                    s = int(self.b[j])
                    if s <= t:
                        tail_i = s + int(np.argmax(h[s:t + 1]))
                        partial = h[tail_i]
                    else:
                        tail_i, partial = -1, -np.inf
            elif b0 is not None and t >= s and h[t] > partial:
                tail_i, partial = t, h[t]
            if b0 is None:
                key = None
                continue
            i0 = b0
            k = i0 + int(np.argmax(self.H[i0:j + 1]))
            fixed = self.fix(j, i0, float(partial) if partial > self.H[k] else -np.inf)
            if fixed is None:
                key = None
                continue
            i0, e4, end, start = fixed
            if e4 > j:
                e5 = tail_i
            else:
                if e4 not in entry_hi:
                    x, y = int(self.a[e4]), int(self.b[e4])
                    entry_hi[e4] = x + int(np.argmax(h[x:y])) if y > x else -1
                e5 = entry_hi[e4]
            if i0 not in entry_lo:
                x, y = int(self.a[i0]), int(self.b[i0])
                entry_lo[i0] = x + int(np.argmin(l[x:y])) if y > x else -1
            s0 = entry_lo[i0]
            if end <= start or e5 < 0 or s0 < 0 or e5 >= t:
                key = None
                continue
            if (i0, e5) != key:
                key, Lx = (i0, e5), e5 + 1 + int(np.argmin(l[e5 + 1:t + 1]))
            elif l[t] < l[Lx]:
                Lx = t
            yield t, i0, s0, e5, Lx, float((end - l[Lx]) / (end - start)), float(start), float(end)
