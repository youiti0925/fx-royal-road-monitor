"""round36: 小さい版の波を「底からの上げ全部」(大きい版の直した作り方を1段下げた物)にする。戻りの数え方を直す。
round34 の部品(code_round34)は読むだけ。big_wave は読み込まない(始まり・端・波の寿命の部分は、33回目が使った版を書き写した)。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = HERE.parents[2]
OUT = ROOT / "round36"
SCR = Path(os.environ.get("R36_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r36"))
os.environ.setdefault("R34_SCR", str(SCR / "r34"))
sys.path.insert(0, str(ROOT / "code_round34"))
import s34 as Q

import numpy as np
import pandas as pd

Z, R, W, G, S, E, B = Q.Z, Q.R, Q.W, Q.G, Q.S, Q.E, Q.B
from common import pivot_flags, push_pivot

LOOK = 250                      # 始まりを探す本数(大きい版から持ち込み。AIの仮定)
EXT = (500, 1000, 2000)         # 窓の左端10本以内なら広げる(持ち込み。AIの仮定)
MARGIN = 10
DIE = 0.786                     # 端の後、波の足の終値が78.6%を越えたら波は終わり(持ち込み。資料の文は損切りの場所の話。波の終わりと読むのはAI)
K_WAVE = 5                      # 波の足の山と谷 左右5本(所有者 M166 は4時間足の絵。1時間足へ持ち込み)
ZONES = {"z38": (0.382, 0.618), "z50": (0.50, 0.618), "z786": (0.382, 0.786)}
AWAY = 0.3                      # 線から「離れた」: 足全体が線+ATR×0.3 の向こう(抜けの幅を当てた。AIの仮定)
G.HI = 0.786                    # 候補は広い帯で作り、後で帯ごとに絞る


# ---------------------------------------------------------------- 大きい版の波(書き写し)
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


def push_states(d, k, lowfirst=frozenset()):
    """向き(押し安値・戻り高値を終値で割るまで同じ。M166)と、その向きの端の足。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l, k)
    seq, st, ext = [], "unknown", -1
    out, exts = [], np.full(len(d), -1)
    for i in range(len(d)):
        j = i - k
        if j >= 0:
            todo = [("H", hi, h), ("L", lo, l)]
            if j in lowfirst:
                todo.reverse()
            for kind, flag, price in todo:
                if flag[j]:
                    push_pivot(seq, kind, j, price[j])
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


def start_index(low, e, look=LOOK):
    first = max(0, e - look + 1)
    i0 = first + int(np.argmin(low[first:e + 1]))
    for w in EXT:
        if w <= look:
            continue
        if i0 - first >= MARGIN or first == 0:
            break
        first = max(0, e - w + 1)
        i0 = first + int(np.argmin(low[first:e + 1]))
    return i0


def held_end(h, l, c, state_up, ext, look=LOOK):
    """波の端の足(買いの向き)。一度上げの向きになったら、終値が78.6%を越えるまで波を持ち続ける(M176)。"""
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
            start = l[start_index(l, e, look)]
            if (c[e + 1:j + 1] < h[e] - DIE * (h[e] - start)).any():
                e = x if (up and x != e) else -1
        out[j] = e
    return out


class Wave:
    """波の足 wd と入る足の配列(買いの向き)から、入る足 t ごとの波。"""

    def __init__(self, wd, state_up, ext, times, tend, h, l, look=LOOK):
        self.H, self.Lw, self.C = wd.h.values, wd.l.values, wd.c.values
        self.look = look
        self.held = held_end(self.H, self.Lw, self.C, state_up, ext, look)
        self.h, self.l = h, l
        self.a = np.searchsorted(times, wd.t.values)                 # 波の足 k の中の入る足 [a[k], b[k])
        self.b = np.searchsorted(times, wd.end.values)
        self.j = np.searchsorted(wd.end.values, tend, side="right") - 1
        self.cache = {}

    def base(self, j):
        """閉じた波の足 j まで: (持っている端の足, 始まり)。"""
        e = int(self.held[j])
        return e, start_index(self.Lw, e, self.look)

    def fix(self, j, i0, tail):
        """端 = 始まりから判断の時までの本当の一番端。端が動いたら始まりを取り直す。終値が78.6%を越えていたら None。"""
        key = (j, i0, tail)
        if key in self.cache:
            return self.cache[key]
        H, L = self.H, self.Lw
        for _ in range(20):
            k = i0 + int(np.argmax(H[i0:j + 1]))
            e4, end = k, H[k]
            if tail > end:
                e4, end = j + 1, tail
            n0 = start_index(L, min(e4, j), self.look)
            if n0 == i0:
                break
            i0 = n0
        else:
            raise AssertionError("始まりが決まらない")
        out = None if (self.C[e4 + 1:j + 1] < end - DIE * (end - L[i0])).any() else (i0, e4, end, L[i0])
        self.cache[key] = out
        return out

    def walk(self):
        """(t, j, i0, 始まりの入る足, 端の入る足, 押しの底の入る足, 戻しの割合, 始まり, 端)。"""
        h, l = self.h, self.l
        entry_lo = {}
        entry_hi = {}
        prevj, partial, s, b0, key, Lx = -2, -np.inf, 0, None, None, -1
        tail_i = -1
        for t in range(1, len(h)):
            j = int(self.j[t])
            if j != prevj:
                prevj = j
                if j < 0 or self.held[j] < 0:
                    b0 = None
                else:
                    b0 = self.base(j)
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
            i0 = b0[1]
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
            yield t, j, i0, s0, e5, Lx, float((end - l[Lx]) / (end - start)), float(start), float(end)


class Whole(Q.Lite):
    """recs を「底からの上げ全部」の波に差し替える。行の start_p は波の始まりの波の足の番号。"""

    def __init__(self, P, bars, name, look=LOOK):
        super().__init__(P, bars, name)
        wd = bars[self.wave].reset_index(drop=True)
        self.wd, self.look = wd, look
        lf = low_first(wd, bars["M1"], K_WAVE)
        st, ext = push_states(wd, K_WAVE, lf)
        self.state = st
        self.side_w = {}
        for s in (1, -1):
            d = R.mirror(wd, s)
            D = self.X.D[s]
            self.side_w[s] = Wave(d, st == ("up" if s > 0 else "down"), ext, D.times, D.tend, D.h, D.l, look)

    def recs(self, s, wave, upper):
        k = (s, "whole")
        if k not in self.cache:
            D, out = self.X.D[s], {}
            for t, j, i0, s0, e5, L, ret, start, end in self.side_w[s].walk():
                if 0.382 <= ret <= 0.786 and np.isfinite(D.a[t]):
                    out[t] = (j, i0, s0, e5, L, ret, start, end, 0.0)
            self.cache[k] = out
        return self.cache[k]

    def push_dir(self, s, T):
        n = int(np.searchsorted(self.wd.end.values, T, side="right"))
        st = self.state[n - 1] if n else "unknown"
        return s * {"up": 1, "down": -1}.get(st, 0)


# ---------------------------------------------------------------- 戻り(直し: 一度はっきり離れてから)
def retests(Ld, brk, away=AWAY, touch=Q.TOUCH, turn="close"):
    """round34 の retests の写し。違い: 抜けた後、足全体が線+ATR×away の向こうに出てから戻った時だけ数える。
    away=None なら round34 と同じ。"""
    X, rows = Ld.X, []
    for b in brk:
        s = 1 if b["side"] == "long" else -1
        D, recs = X.D[s], Ld.recs(s, True, True)
        t0, ref, e5 = b["i"], b["ref_i"], b["end_i"]
        r0 = (b["j"], b["start_p"], b["start_i"], e5, b["low_i"], b["retrace"], s * b["wave_start"], s * b["wave_end"], 0.0)
        if b["form"] == "SH":
            si, bi = b["s_i"], b["b_i"]
            line = lambda i: D.h[si] + (D.h[bi] - D.h[si]) / (bi - si) * (i - si)
            c1, c2 = b["c1_i"], b["c2_i"]
            other = lambda i: D.l[c1] + (D.l[c2] - D.l[c1]) / (c2 - c1) * (i - c1)
            x1 = max(bi, c2)
            alive = lambda i: i - x1 <= x1 - si and line(i) > other(i)
            origin = si
        else:
            alive = lambda i: True
            lv0 = D.h[b["a1"]]
            line = lambda i: lv0
            origin = b["a1"]
        end = D.h[e5]
        inside, pending, n, first, peak = False, False, 0, -1, D.h[t0]
        left = away is None
        for u in range(t0 + 1, len(D.c)):
            lv, a = line(u), D.a[u]
            if not alive(u) or D.h[u] > end or D.c[u] < lv - Q.BACK * a:
                break
            rec = recs.get(u)
            if rec is not None and (rec[1], rec[3]) != (b["start_p"], e5):
                break
            if away is not None and D.l[u] > lv + away * a:
                left, inside = True, False
            elif D.l[u] <= lv + touch * a:
                if not inside and left:
                    n += 1
                    inside = True
                    if away is not None:
                        left = False
                    if not pending:
                        first, pending, before = u, True, peak
            else:
                inside = False
            peak = max(peak, D.h[u])
            if not pending:
                continue
            ok = D.c[u] > lv and D.c[u] > D.o[u] and D.c[u] > (D.c[u - 1] if turn == "close" else D.h[u - 1])
            if not ok:
                continue
            pending = False
            if rec is None or not (G.LO <= rec[5] <= G.HI):
                continue
            low = D.l[first:u + 1].min()
            row = Z.make_row(Ld, s, u, r0, ref, lv, b["form"], low3_i=b["low3_i"], a1=b["a1"], etype="戻り",
                             break_i=t0, touch_i=first, ret_no=n, depth_atr=round(float((before - low) / a), 2),
                             age_bars=u - t0, origin_i=int(origin), brk_retrace=b["retrace"],
                             **{k: b[k] for k in ("shape", "s_i", "b_i", "c1_i", "c2_i") if k in b and b["form"] == "SH"})
            if row:
                rows.append(row)
                if row["dead"]:
                    break
    return rows


def line_breaks(Ld, r):
    """K23 の賞味期限(ブレイク回数): 線の始まりから判断の足まで、終値が線を ATR×0.3 上に抜けた回数。"""
    s = 1 if r["side"] == "long" else -1
    D = Ld.X.D[s]
    t = r["i"]
    if r["form"] == "SH":
        o, bi = r["s_i"], r["b_i"]
        x = np.arange(o, t + 1)
        lv = D.h[o] + (D.h[bi] - D.h[o]) / (bi - o) * (x - o)
    else:
        o = r["a1"]
        x = np.arange(o, t + 1)
        lv = np.full(len(x), D.h[o])
    up = D.c[o:t + 1] > lv + 0.3 * D.a[o:t + 1]
    return int((up[1:] & ~up[:-1]).sum())


# ---------------------------------------------------------------- 決まりを見る
class Ctx(Q.Ctx):
    def fair(self, r):
        f = super().fair(r)
        s = 1 if r["side"] == "long" else -1
        Ld = self.K.lad[r["ladder"]]
        D = Ld.X.D[s]
        t, L = r["i"], r["low_i"]
        end, start = s * r["wave_end"], s * r["wave_start"]
        pts = {r["ref_i"], r["ref_i"] + 1, L, L + 1} | ({r["low3_i"], r["low3_i"] + 1} if r["low3_i"] >= 0 else set())
        for z, (lo, hi) in ZONES.items():
            x, y = end - hi * (end - start), end - lo * (end - start)
            f[f"rev_{z}"] = any(i <= t and x <= D.l[i] <= y and R.candle(D.o, D.h, D.l, D.c, D.a, i) for i in pts)
        f["h1_zig"] = f["h1"]
        if isinstance(Ld, Whole):
            T = np.datetime64(pd.Timestamp(r["time"]))
            push = int(Ld.push_dir(s, T) == 1)
            zig = int(f["h1"] == 1)
            for k in ("five", "five_h1", "five_h14", "five_h115", "five_all"):
                f[k] += push - zig                        # 5つの見方の「ダウ」の1票を、大きい版の向きの決め方にする
            f["h1_push"] = Ld.push_dir(s, T)
        return f


def required(r, zone="z38", same4=True, wave="whole", h1="none", confirm=False):
    """必須の決まり(round34 と同じ物)。
    wave="leg" は1時間足の直近の山谷の向き(h1_zig)が要る(round34のまま)。
    wave="whole" は判断の時の1時間足の向きを求めない(M176。h1="zig" / "sell_push" は別の読み)。"""
    f = dict(r["f"])
    candle = int(f[f"rev_{zone}"] or f["confirm"]) - int(f["reversal"] or f["confirm"])     # 帯を変えた時は反転の足の帯も同じにする
    f["reversal"] = f[f"rev_{zone}"]
    for key in ("h1", "h14", "h115", "all"):
        f[f"pa_{key}"] = f["reversal"] or f["confirm"] or f[f"axes_{key}"] - int(f["axis_a"]) - int(f["axis_b"]) > 0
        f[f"five_{key}"] += candle
    if not all(R.REQUIRED[k][1](f) for k in Q.OTHERS):
        return False
    h4ok = f["h4"] == 1 if same4 else f["h4"] != -1
    if r["etype"] == "抜け" and not (f["bu"] and (f["h4"] == 1 or not same4)):
        return False
    if wave == "leg" or h1 == "zig":
        if f["h1_zig"] != 1:
            return False
    if h1 == "sell_push" and r["side"] == "short" and f.get("h1_push") != 1:
        return False
    if confirm and not f["confirm"]:
        return False
    return bool(f["five_all"] >= 3 and f["axes_all"] >= 2 and f["line_all"] and f["pa_all"] and h4ok)


# ---------------------------------------------------------------- 作る・選ぶ
def make(Ld, C, away=AWAY, returns=True):
    """1段ぶんの抜け / 次の足を待った抜け / 戻り(直し後と直し前)。"""
    brk = Q.breaks(Ld)
    ret = retests(Ld, brk, away) if returns else []
    old = retests(Ld, brk, None) if returns else []
    nxt = [x for x in (Q.next_bar(C.K, r) for r in brk) if x]
    cache = {}

    def usable(r):
        return not r["dead"] and (Q.retarget(C, r, "wave") is not None or Q.retarget(C, r, "swing") is not None)

    def feat(r):
        k = (r["side"], r["i"], r["form"], r["etype"], r["low_i"], r["ref_i"], r["level"], r["stop"])
        if k not in cache:
            cache[k] = (C.fair(r), {kind: Q.retarget(C, r, kind) for kind in ("wave", "swing")})
        f, tg = cache[k]
        x = dict(r, f=f, tg={kind: (None if v is None else (v["target"], v["target_pips"], v["rr"])) for kind, v in tg.items()})
        x.setdefault("brk_retrace", x["retrace"])
        x.setdefault("age_bars", 0)
        x["line_breaks"] = line_breaks(Ld, r)
        return x

    pack = lambda rows: [feat(r) for r in rows if usable(r)]
    return dict(brk=pack(brk), nxt=pack(nxt), ret=pack(ret), old=pack(old))


def pick(data, lads, kind="wave", zone="z38", req=None, wait=True, ret="ret"):
    lo, hi = ZONES[zone]
    rows = []
    for n in lads:
        rows += Q.at_target(data[n]["nxt" if wait else "brk"], kind)
        if ret:
            rows += Q.at_target(data[n][ret], kind)
    rows = [r for r in rows if lo <= r["retrace"] <= hi and lo <= r["brk_retrace"] <= hi]
    if req is not None:
        rows = [r for r in rows if required(r, zone, **req)]
    return rows


def select(rows, one_bar=True):
    """形ごと・押しごとの最初 → 同じ向き1時間以内は1つ。抜けと戻りは別々に選ぶ。
    one_bar=True: 同じ足・同じ向きの「抜け」と「戻り」は1回(抜けを残す)。"""
    d = Q.both(rows)
    if len(d) and one_bar:
        d = d.sort_values(["time", "side", "etype"], key=lambda c: c.map({"抜け": 0, "戻り": 1}) if c.name == "etype" else c, kind="stable")
        d = d.drop_duplicates(["time", "side"]).drop(columns="number").reset_index(drop=True)
        d.insert(0, "number", range(1, len(d) + 1))
    return d


def independent(d, hours=4):
    """同じ向きで、同じ押し、または4時間以内なら1つの機会。"""
    if not len(d):
        return 0
    x = d.reset_index(drop=True)
    t = pd.to_datetime(x.time).values
    par = list(range(len(x)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    for i in range(len(x)):
        for k in range(i):
            if x.side[i] == x.side[k] and ((x.start_p[i] == x.start_p[k] and x.pull_end[i] == x.pull_end[k])
                                           or abs(t[i] - t[k]) <= np.timedelta64(hours, "h")):
                par[find(i)] = find(k)
    return len({find(i) for i in range(len(x))})


_ASK = None


def spread(times):
    """判断の時の直前の1分足の 売値と買値の差(pips)。2025-07-01 より前だけ読む。"""
    global _ASK
    if _ASK is None:
        parts = []
        for y in (2022, 2023, 2024, 2025):
            d = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose", "AskClose"])
            d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
            parts.append(d[(d.t >= "2022-01-01") & (d.t < "2025-07-01")])
        x = pd.concat(parts).sort_values("t")
        _ASK = (x.t.values, ((x.AskClose - x.BidClose) * 100).values)
    return _ASK[1][np.searchsorted(_ASK[0], pd.to_datetime(times).values) - 1]


class Book:
    def __init__(self, names, wave="whole", P=None, bars=None, look=LOOK):
        if bars is None:
            P, bars = Z.load()
        assert bars["M1"].t.max() < pd.Timestamp("2025-07-01") and bars["M1"].t.min() >= pd.Timestamp("2022-01-01")
        self.P, self.bars = P, bars
        self.lad = {n: (Whole(P, bars, n, look) if wave == "whole" else Q.Lite(P, bars, n)) for n in names}
