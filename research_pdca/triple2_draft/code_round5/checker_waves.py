"""点検役が自分で書いた数え直し(作った本人のコードは比べる時だけ読む)。
1分足 → 4時間足(ニューヨーク17時区切り)→ 向き(押し安値を終値で割るまで同じ)→ 波の深さ。
勝ち負け・その後に利確や損切りに届いたかは計算しない。
使い方: python checker_waves.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
CACHE = Path("/tmp/claude-0/s/297670254253/scratchpad/chk")
K, LOOK = 5, 250


def m1():
    f = CACHE / "m1.pkl"
    if f.exists():
        return pd.read_pickle(f)
    parts = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=[0, 1, 2, 3, 4])
        d.columns = ["t", "o", "h", "l", "c"]
        d["t"] = pd.to_datetime(d["t"], format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d)
    d = pd.concat(parts).sort_values("t")
    d = d[(d.t >= "2022-01-01") & (d.t < "2025-07-01")].reset_index(drop=True)
    d.to_pickle(f)
    return d


def h4bars(d):
    ny = d.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    key = (ny - pd.Timedelta(hours=17)).dt.floor("4h")
    g = d.groupby(key)
    b = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(),
                      "t0": g.t.first(), "t1": g.t.last()}).reset_index(drop=True)
    return b


def pivots(h, l, k):
    n = len(h)
    out = []   # (confirm_bar, kind, idx)
    for c in range(k, n - k):
        if all(h[c] > h[c - j] for j in range(1, k + 1)) and all(h[c] >= h[c + j] for j in range(1, k + 1)):
            out.append((c + k, "H", c))
        if all(l[c] < l[c - j] for j in range(1, k + 1)) and all(l[c] <= l[c + j] for j in range(1, k + 1)):
            out.append((c + k, "L", c))
    return out


def direction(h, l, c, k):
    """向き、今の向きの一番端、端より前の直近の谷(山)。自分で書いた版。"""
    n = len(h)
    piv = pivots(h, l, k)
    pi = 0
    seq = []
    st, ext = "unknown", -1
    S, E, PP = [], np.full(n, -1), np.full(n, -1)
    for i in range(n):
        while pi < len(piv) and piv[pi][0] <= i:
            _, kind, x = piv[pi]
            pi += 1
            price = h[x] if kind == "H" else l[x]
            if seq and seq[-1][0] == kind:
                old = seq[-1][2]
                if (kind == "H" and price > old) or (kind == "L" and price < old):
                    seq[-1] = (kind, x, price)
            else:
                seq.append((kind, x, price))
        highs = [x for kd, x, _ in seq if kd == "H"]
        lows = [x for kd, x, _ in seq if kd == "L"]
        if st == "unknown":
            if highs and c[i] > h[highs[-1]]:
                st, ext = "up", i
            elif lows and c[i] < l[lows[-1]]:
                st, ext = "down", i
        elif st == "up":
            if h[i] > h[ext]:
                ext = i
            p = [x for x in lows if x < ext]
            if p and c[i] < l[p[-1]]:
                st = "down"
                ext = ext + int(np.argmin(l[ext:i + 1]))
        else:
            if l[i] < l[ext]:
                ext = i
            p = [x for x in highs if x < ext]
            if p and c[i] > h[p[-1]]:
                st = "up"
                ext = ext + int(np.argmax(h[ext:i + 1]))
        S.append(st)
        if st != "unknown":
            E[i] = ext
            p = [x for x in (lows if st == "up" else highs) if x < ext]
            PP[i] = p[-1] if p else -1
    return np.array(S), E, PP


def measure(b, st, E, PP, want):
    """want='up' は買いの側。売りは値段をさかさにして同じ式。"""
    if want == "up":
        h, l, c = b.h.values, b.l.values, b.c.values
    else:
        h, l, c = -b.l.values, -b.h.values, -b.c.values
    n = len(h)
    edges = [0] + [i for i in range(1, n) if st[i] != st[i - 1]] + [n]
    push, per = [], []
    for a0, b0 in zip(edges[:-1], edges[1:]):
        if st[a0] != want:
            continue
        mw = mc = 0.0
        last_push = np.nan
        for j in range(a0, b0):
            e = E[j]
            a = max(0, e - LOOK + 1)
            start = l[a:e + 1].min()
            rng = h[e] - start
            if rng <= 0:
                continue
            if j > e:
                mw = max(mw, (h[e] - l[e + 1:j + 1].min()) / rng)
                mc = max(mc, (h[e] - c[e + 1:j + 1].min()) / rng)
            if PP[j] >= 0:
                last_push = (h[e] - l[PP[j]]) / rng
                push.append(last_push)
        # 向きが変わった足の終値の深さ
        flip = np.nan
        if b0 < n:
            e = E[b0 - 1]
            a = max(0, e - LOOK + 1)
            flip = (h[e] - c[b0]) / (h[e] - l[a:e + 1].min())
        per.append((mw, mc, flip))
    push = np.array(push)
    per = np.array(per)
    print(f"[{'買い' if want == 'up' else '売り'}] 区間 {len(per)}  4時間足の本数(押し安値あり) {len(push)}")
    print(f"  押し安値(戻り高値)の深さ 真ん中 {np.median(push):.3f}  50%より浅い {int((push < .5).sum())}/{len(push)} = {(push < .5).mean():.1%}")
    print(f"  向きが続く間に50%まで: ヒゲ {int((per[:, 0] >= .5).sum())}  終値 {int((per[:, 1] >= .5).sum())}")
    f = per[:, 2][~np.isnan(per[:, 2])]
    print(f"  向きが終わった足の終値が50%より浅い {int((f < .5).sum())}/{len(f)}")


if __name__ == "__main__":
    d = m1()
    b = h4bars(d)
    h, l, c = b.h.values, b.l.values, b.c.values
    st, E, PP = direction(h, l, c, K)
    print("4時間足", len(b), " 向きの本数", {k: int((st == k).sum()) for k in ("up", "down", "unknown")})
    measure(b, st, E, PP, "up")
    measure(b, st, E, PP, "down")
    if "--compare" in sys.argv:   # 作った本人の物と1本ずつ比べる
        sys.path.insert(0, str(REPO / "research_pdca/triple2/code"))
        sys.dont_write_bytecode = True
        from common import Params, load_bars, push_states
        P = Params()
        B = load_bars(P)["H4"]
        s2, _, e2, p2 = push_states(B, P.k_h4)
        print("足の数", len(b), len(B), " OHLCの違い", float(np.abs(b[["o", "h", "l", "c"]].values - B[["o", "h", "l", "c"]].values).max()) if len(b) == len(B) else "本数が違う")
        print("向きの違い", int((st != s2).sum()), " 端の違い", int((E != e2).sum()), " 押し安値の違い", int((PP != p2).sum()))
    pd.to_pickle(dict(b=b, st=st, E=E, PP=PP), CACHE / "h4.pkl")
