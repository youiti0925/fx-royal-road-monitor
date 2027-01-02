"""Wave shape / range recognition. Observation only: no trade outcomes anywhere."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own

T0, T1 = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
TFS = ("D", "H4", "H1")
CANDS = ("A", "B", "C")


def load_bars():
    m = own.load()
    assert m.t.max() < T1
    m = m[m.t >= T0].reset_index(drop=True)
    out = {}
    for tf in TFS:
        b = own.bars(m, tf)
        start = pd.DatetimeIndex(b["start"])
        keep = np.ones(len(start), bool)
        if tf in ("H4", "D"):
            ny = start.tz_localize("UTC").tz_convert("America/New_York")
            keep &= ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        keep &= np.asarray(pd.DatetimeIndex(b["end"]) <= T1)
        out[tf] = {k: v[keep] for k, v in b.items()}
    return out


class Swings:
    """Feed bars one by one; .p is the alternating list [type, bar, price, known_bar] known so far."""
    def __init__(self, b, cand):
        self.h, self.l, self.a, self.cand, self.p = b["h"], b["l"], b["a"], cand, []
        self.dir, self.hi, self.lo = 0, 0, 0

    def add(self, typ, p, price, i):
        sg = 1 if typ == "H" else -1
        if self.p and self.p[-1][0] == typ:
            if sg * (price - self.p[-1][2]) > 0:
                self.p[-1] = [typ, p, price, i]; return True
            return False
        if self.p and self.cand == "C" and not abs(price - self.p[-1][2]) >= 5 * self.a[p]:
            return False
        self.p.append([typ, p, price, i]); return True

    def step(self, i):
        h, l, a = self.h, self.l, self.a
        if self.cand == "B":
            return self.zig(i)
        k = 5 if self.cand == "A" else 10
        p = i - k
        if p < k or not np.isfinite(a[p]):
            return False
        found = []
        if h[p] > h[p-k:p].max() and h[p] >= h[p+1:i+1].max(): found.append(("H", p, h[p]))
        if l[p] < l[p-k:p].min() and l[p] <= l[p+1:i+1].min(): found.append(("L", p, l[p]))
        if len(found) == 2 and self.p and self.p[-1][0] == "L": found.reverse()
        ch = False
        for f in found: ch |= self.add(*f, i)
        return ch

    def zig(self, i):
        h, l, a = self.h, self.l, self.a
        if h[i] > h[self.hi]: self.hi = i
        if l[i] < l[self.lo]: self.lo = i
        up = self.dir >= 0 and i > self.hi and np.isfinite(a[self.hi]) and h[self.hi] - l[i] >= 3 * a[self.hi]
        dn = self.dir <= 0 and i > self.lo and np.isfinite(a[self.lo]) and h[i] - l[self.lo] >= 3 * a[self.lo]
        if up and dn:
            up, dn = self.hi < self.lo, self.lo <= self.hi
        if up:
            p = self.hi; self.add("H", p, h[p], i); self.dir = -1
            self.lo = p + 1 + int(np.argmin(l[p+1:i+1])); return True
        if dn:
            p = self.lo; self.add("L", p, l[p], i); self.dir = 1
            self.hi = p + 1 + int(np.argmax(h[p+1:i+1])); return True
        return False


def analyse(b, cand, keep=False):
    """state per bar: 1 up, -1 down, 0 range, 9 unknown (all from information at that bar's close)."""
    c, n = b["c"], len(b["c"])
    S = Swings(b, cand)
    st = np.full(n, 9); wave = [None] * n
    changes, boxes = [], []
    box = None; ver = 0; used = -1; broken = -1; trend = 0; prev = 9; cause = 0
    for i in range(n):
        if S.step(i):
            ver += 1; cause = S.p[-1][1]
        H = [x for x in S.p if x[0] == "H"][-2:]; L = [x for x in S.p if x[0] == "L"][-2:]
        s, why = 9, cause
        if len(H) == 2 and len(L) == 2:
            raw = 1 if H[1][2] > H[0][2] and L[1][2] > L[0][2] else -1 if H[1][2] < H[0][2] and L[1][2] < L[0][2] else 0
            if keep:
                if broken != ver and raw != 0: trend = raw
                if (trend == 1 and c[i] < L[1][2]) or (trend == -1 and c[i] > H[1][2]):
                    trend = 0; broken = ver; why = i
                s = trend
            else:
                s = raw
                if broken == ver: s = 0
                elif (s == 1 and c[i] < L[1][2]) or (s == -1 and c[i] > H[1][2]):
                    s = 0; broken = ver; why = i
        st[i] = s
        if s != prev:
            changes.append(dict(known=i, began=min(why, i), state=s))
            prev = s
        if s in (1, -1):
            end = H[1] if s == 1 else L[1]
            st_type = "L" if s == 1 else "H"
            start = next((x for x in reversed(S.p) if x[0] == st_type and x[1] < end[1]), None)
            if start is not None: wave[i] = (s, start[1], end[1], start[2], end[2])
        if box is not None:
            out = c[i] > box["top"] or c[i] < box["bot"]
            if s != 0 or out:
                box.update(end=i, why="close_left" if out else "trend"); used = ver; box = None
        elif s == 0 and ver != used:
            top, bot = max(H[0][2], H[1][2]), min(L[0][2], L[1][2])
            if top > bot and bot <= c[i] <= top:
                box = dict(known=i, end=n - 1, why="data_end", top=top, top_in=min(H[0][2], H[1][2]), bot=bot,
                           bot_in=max(L[0][2], L[1][2]), first=min(x[1] for x in H + L))
                boxes.append(box)
    return dict(st=st, piv=S.p, boxes=boxes, changes=changes, wave=wave)
