"""round11 点検役の数え直し(L0 と L1)。作った人のコード(finder.py, common.py, find_scenes.py)は読み込まない。
元の1分足 csv から、文で書かれた決まり(round10/PREREG_draft.md と ASSUMPTIONS.csv の文)を自分で書いた。
数えるのは場面の数だけ。勝ち負け、利確や損切りに届いたか、判断の足より後の値動きは計算しない。
使い方: python mine.py L0      python mine.py L1
        後ろに realdir = 売りの向きを作った人と同じ決め方にする / noalt = 山谷を交互に並べ直さない(比べる用)
注意: 書く前に finder.py を読んでいる。上の足の向きの細かい所(終値で線を越えた足で向きを変える、の続け方)は、文に無いので作った人と同じ読みにした。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "data/ohlc/fxcm_m1"
OUT = REPO / "research_pdca/triple2_draft/round11"
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad/r11")
SETS = {"L0": ("4h", "15min", "1D"), "L1": ("1h", "5min", "4h")}     # 波の足, 入る足, 上の足
K = 5            # 山谷は左右5本
N_ATR = 14
LOOK = 250       # 波の始点を探す本数
DEAD = 0.786
ZONE = (0.382, 0.786)
ALT_SEQ = True   # 山と谷を交互に並べる(S05)。False = 並べ直さず、確定した山谷をそのまま使う
REAL_DIR = False  # 売りの向きの決め方。False = 上下を逆にした足で決める(私の読み) / True = 元の足で決めて名前だけ逆にする(作った人のやり方)
TURN = {"up": "down", "down": "up", "range": "range", None: None}


# ------------------------------------------------------------------ 足
def minute_bars():
    p = SCRATCH / "mine_m1.pkl"
    if p.exists():
        return pd.read_pickle(p)
    parts = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d.columns = ["t", "o", "h", "l", "c"]
        d["t"] = pd.to_datetime(d["t"], format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d)
    m = pd.concat(parts).sort_values("t")
    m = m[(m.t >= "2022-01-01") & (m.t < "2025-07-01")].drop_duplicates("t").reset_index(drop=True)
    m.to_pickle(p)
    return m


def make(m, freq):
    """freq が 4h と 1D はニューヨーク17時区切り。ほかは毎時0分から。start と end は世界標準時。"""
    if freq in ("4h", "1D"):
        off = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").map(lambda x: x.utcoffset())
        shift = pd.to_timedelta(off) + pd.Timedelta("7h")          # NY17時 → 0時
        start = (m.t + shift).dt.floor(freq) - shift
    else:
        start = m.t.dt.floor(freq)
    g = m.groupby(start.values, sort=True)
    d = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
    d["start"] = d.index
    d["end"] = d.index + pd.Timedelta(freq)
    d = d.reset_index(drop=True)
    tr = np.maximum(d.h - d.l, np.maximum((d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs())).values.copy()
    tr[0] = d.h[0] - d.l[0]
    a = np.full(len(d), np.nan)
    a[N_ATR - 1] = tr[:N_ATR].mean()
    for i in range(N_ATR, len(d)):
        a[i] = (a[i - 1] * (N_ATR - 1) + tr[i]) / N_ATR
    d["atr"] = a
    return d


def flipped(d):
    m = d.copy()
    m["o"], m["h"], m["l"], m["c"] = -d.o, -d.l, -d.h, -d.c
    return m


# ------------------------------------------------------------------ 山と谷
def swings(h, l):
    """山: 左5本より高く、右5本以上(同じ高さは先の足)。使えるのは5本後。"""
    n = len(h)
    top, bot = np.zeros(n, bool), np.zeros(n, bool)
    for i in range(K, n - K):
        top[i] = h[i] > h[i - K:i].max() and h[i] >= h[i + 1:i + K + 1].max()
        bot[i] = l[i] < l[i - K:i].min() and l[i] <= l[i + 1:i + K + 1].min()
    return top, bot


def sequences(h, l):
    """足 i の時点で確定している山谷の並び(足 i-5 まで)。ALT_SEQ なら交互に直す。"""
    top, bot = swings(h, l)
    seq, out = [], []
    for i in range(len(h)):
        j = i - K
        if j >= 0:
            for kind, flag, price in (("H", top[j], h[j]), ("L", bot[j], l[j])):
                if not flag:
                    continue
                if ALT_SEQ and seq and seq[-1][0] == kind:
                    if (price > seq[-1][2]) if kind == "H" else (price < seq[-1][2]):
                        seq = seq[:-1] + [(kind, j, price)]
                else:
                    seq = seq + [(kind, j, price)]
        out.append(seq)
    return out


def wave_direction(d):
    """波の足の向き: 押し安値(端より前の最後の谷)を終値で割るまで上。割ったら下。戻り値は向きと端の足。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    seqs = sequences(h, l)
    way, edge = None, -1
    ways, edges = [], []
    for i in range(len(d)):
        tops = [p[1] for p in seqs[i] if p[0] == "H"]
        bots = [p[1] for p in seqs[i] if p[0] == "L"]
        if way is None:
            if tops and c[i] > h[tops[-1]]:
                way, edge = "up", i
            elif bots and c[i] < l[bots[-1]]:
                way, edge = "down", i
        elif way == "up":
            if h[i] > h[edge]:
                edge = i
            before = [x for x in bots if x < edge]
            if before and c[i] < l[before[-1]]:
                way, edge = "down", edge + int(np.argmin(l[edge:i + 1]))
        else:
            if l[i] < l[edge]:
                edge = i
            before = [x for x in tops if x < edge]
            if before and c[i] > h[before[-1]]:
                way, edge = "up", edge + int(np.argmax(h[edge:i + 1]))
        ways.append(way)
        edges.append(edge)
    return ways, edges


def upper_direction(d):
    """上の足の向き(ダウ): 最後の山2つ谷2つが両方切り上げ=上、両方切り下げ=下、ほか=レンジ。
    上の時に、直近の切り上げた谷を終値が割った足で下に変える(下は逆)。山谷がそれに追い付いたら元の決め方に戻る。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    seqs = sequences(h, l)
    forced, out = None, []
    for i in range(len(d)):
        tops = [p[2] for p in seqs[i] if p[0] == "H"]
        bots = [p[2] for p in seqs[i] if p[0] == "L"]
        if len(tops) < 2 or len(bots) < 2:
            base = None
        elif tops[-1] > tops[-2] and bots[-1] > bots[-2]:
            base = "up"
        elif tops[-1] < tops[-2] and bots[-1] < bots[-2]:
            base = "down"
        else:
            base = "range"
        if forced == base:
            forced = None
        now = forced or base
        if i > 0 and now == "up":
            b = bots[-12:]
            lv = next((b[n] for n in range(len(b) - 1, 0, -1) if b[n] > b[n - 1]), None)
            if lv is not None and c[i] < lv <= c[i - 1]:
                forced = "down"
        elif i > 0 and now == "down":
            t_ = tops[-12:]
            lv = next((t_[n] for n in range(len(t_) - 1, 0, -1) if t_[n] < t_[n - 1]), None)
            if lv is not None and c[i] > lv >= c[i - 1]:
                forced = "up"
        if forced == base:
            forced = None
        out.append(forced or base)
    return out


def kept_wave(w, ways, edges):
    """足ごとの、続いている上げ波の端。高値を越えたら端を動かす。終値が78.6%を越えたら捨てる。"""
    h, l, c = w.h.values, w.l.values, w.c.values
    e, out = -1, []
    for j in range(len(w)):
        up = ways[j] == "up"
        if e < 0:
            e = edges[j] if up else -1
        elif j > e and h[e + 1:j + 1].max() > h[e]:
            e = e + 1 + int(np.argmax(h[e + 1:j + 1]))
        if e >= 0:
            start = l[max(0, e - LOOK + 1):e + 1].min()
            if (c[e + 1:j + 1] < h[e] - DEAD * (h[e] - start)).any():
                e = edges[j] if (up and edges[j] != e) else -1
        out.append(e)
    return out


# ------------------------------------------------------------------ 場面を探す(買いの形。売りは上下を逆にした足)
def search(side, E, W, U, real=None):
    o, h, l, c, a = (E[x].values for x in ("o", "h", "l", "c", "atr"))
    wh, wl = W.h.values, W.l.values
    if real is None:
        ways, edges = wave_direction(W)
        upper = upper_direction(U)
    else:
        ways, edges, upper = [TURN[x] for x in real[0]], real[1], [TURN[x] for x in real[2]]
    held = kept_wave(W, ways, edges)
    e_end, e_start = E.end.values, E.start.values
    jw = np.searchsorted(W.end.values, e_end, side="right") - 1        # 判断の足までに確定した波の足
    ju = np.searchsorted(U.end.values, e_end, side="right") - 1
    first_in = np.searchsorted(e_start, W.start.values, side="left")      # 波の足の中の、入る足の範囲
    after_in = np.searchsorted(e_end, W.end.values, side="right")
    top, bot = swings(h, l)
    gap = np.r_[False, np.diff(e_start) > np.timedelta64(3, "h")]
    beside = gap | np.r_[gap[1:], False]
    rows, waves, in_zone, all_waves = [], set(), set(), set()
    key, low, st = None, -1, None
    for t in range(1, len(E)):
        j = jw[t]
        if j < 0 or ju[t] < 0 or np.isnan(a[t]) or held[j] < 0:
            key = st = None
            continue
        e = held[j]
        b0 = max(0, e - LOOK + 1)
        i0 = b0 + int(np.argmin(wl[b0:e + 1]))
        start, end = wl[i0], wh[e]
        x, y = first_in[e], after_in[e]
        e5 = x + int(np.argmax(h[x:y])) if y > x else x
        s = after_in[j]                                 # できかけの波の足
        if s <= t and h[s:t + 1].max() > end:
            e5 = s + int(np.argmax(h[s:t + 1]))
            end = h[e5]
        if end <= start or e5 >= t:
            key = st = None
            continue
        if key != (i0, e5):
            key, low, st = (i0, e5), e5 + 1 + int(np.argmin(l[e5 + 1:t + 1])), None
        elif l[t] < l[low]:
            low, st = t, None
        up_bad = upper[ju[t]] == "down"
        depth = (end - l[low]) / (end - start)
        all_waves.add((side, i0))
        if not up_bad:
            waves.add((side, i0))
            if ZONE[0] <= depth <= ZONE[1]:
                in_zone.add((side, e5))
        if t <= low:
            continue

        def row(kind, neck, nb, q):
            stop = l[low] - 0.5 * a[t]
            pts = [low, nb] + ([q] if q >= 0 else [])
            rows.append(dict(side=side, kind=kind, i=t, time=str(pd.Timestamp(e_end[t])), end_i=e5, depth=depth,
                             up_bad=up_bad, gap_bad=bool(beside[pts].any()), entry=c[t], stop=stop, target=end,
                             neck=neck, low=l[low], ratio=(end - c[t]) / (c[t] - stop)))

        if st is None:
            # ネック: 底を2回試した時は、底と最後の試しの間の一番高い所。ほかは、底の手前の最後の確定した山
            conf = t - K                                               # ここまでの山谷が確定している
            tests = [i for i in range(low + 1, conf + 1) if bot[i] and l[i] - l[low] <= 0.5 * a[low]]
            if tests:
                q = tests[-1]
                nb = low + 1 + int(np.argmax(h[low + 1:q]))
            else:
                q = -1
                wait = any(h[i] > h[i - K:i].max() and h[i] >= h[i + 1:t + 1].max() for i in range(max(conf + 1, e5 + 1), low))
                if wait:
                    continue
                cand = [i for i in range(e5 + 1, min(low - 1, conf) + 1) if top[i]]
                if not cand:
                    continue
                nb = cand[-1]
            neck = h[nb]
            if c[t] >= neck + 0.3 * a[t]:
                late = any(c[u] - 0.3 * a[u] >= neck for u in range(low + 1, t))
                st = dict(at=t, neck=neck, nb=nb, q=q, n=0, on=False, over=late)
                row("late" if late else "A", neck, nb, q)
        elif not st["over"]:
            if t - st["at"] > 24:
                st["over"] = True
                continue
            neck = st["neck"]
            if l[t] <= neck + 0.3 * a[t]:
                if not st["on"]:
                    st["n"] += 1
                st["on"] = True
            else:
                st["on"] = False
            if st["n"] > 2:
                st["over"] = True
            elif st["n"] and c[t] > h[t - 1] and c[t] > neck:
                st["over"] = True
                row("B", neck, st["nb"], st["q"])
    return rows, waves, in_zone, all_waves


def main(name):
    wf, ef, uf = SETS[name]
    m = minute_bars()
    E, W, U = make(m, ef), make(m, wf), make(m, uf)
    rows, waves, zone, allw = [], set(), set(), set()
    real = (*wave_direction(W), upper_direction(U))
    for side in ("long", "short"):
        f = (lambda d: d) if side == "long" else flipped
        r, w, z, aw = search(side, f(E), f(W), f(U), real if (REAL_DIR and side == "short") else None)
        rows += r
        waves |= w
        zone |= z
        allw |= aw
    ev = pd.DataFrame(rows).sort_values(["i", "side", "kind"]).reset_index(drop=True)
    for col in ("entry", "stop", "target", "neck", "low"):
        ev[col] = np.where(ev.side == "long", ev[col], -ev[col]).round(3)
    ok = ev[~ev.up_bad & ~ev.gap_bad & ev.depth.between(*ZONE) & ev.kind.isin(["A", "B"])]
    first = ok.drop_duplicates(["side", "end_i", "kind"]).drop_duplicates(["i", "side"])     # 押しごと・入り方ごとに最初の1回
    fin = first[first.ratio >= 2].reset_index(drop=True)
    sc = fin.drop_duplicates(["side", "end_i"])
    tag = ("" if ALT_SEQ else "_noalt") + ("_realdir" if REAL_DIR else "")
    fin.to_csv(OUT / f"mine_{name}{tag}.csv", index=False, encoding="utf-8-sig")
    print(name, "ALT_SEQ", ALT_SEQ, "REAL_DIR", REAL_DIR, "| waves all", len(allw), "| waves upper ok", len(waves), "| in zone", len(zone), "| turned", len(first.drop_duplicates(["side", "end_i"])),
          "| scenes", len(sc), "| entries", len(fin), dict(fin.kind.value_counts()),
          "| buy/sell scenes", int((sc.side == "long").sum()), int((sc.side == "short").sum()))
    pub = pd.read_csv(OUT.parent / f"round10/scenes_{name}.csv", encoding="utf-8-sig")
    a = set(zip(fin.time, fin.side, fin.kind))
    b = set(zip(pub.time, pub.side, pub.kind))
    print("  same entries", len(a & b), "| only mine", sorted(a - b), "| only theirs", sorted(b - a))
    mg = fin.merge(pub, on=["time", "side", "kind"], suffixes=("", "_pub"))
    for col, other in (("entry", "entry"), ("stop", "stop"), ("target", "g1"), ("neck", "neck"), ("low", "low")):
        oc = other + "_pub" if other == col else other
        print("  max diff", col, float((mg[col] - mg[oc]).abs().max()) if len(mg) else None)


if __name__ == "__main__":
    ALT_SEQ = "noalt" not in sys.argv
    REAL_DIR = "realdir" in sys.argv
    main(sys.argv[1])
