"""round33: 候補の行を作る。python build33.py <名前>
名前: old(直し前=round31) / end(波の端の直し) / free(端の直し+戻りの回数で切らない)。形は s_old s_end(3点) と o_old o_end(所有者の線)。
行は判断の足までで決まる。成績は計算しない。"""
import sys
from types import SimpleNamespace

import lib33 as B
from lib33 import F, R, np, pd
import shapes33 as S

CAND = B.SCR / "cand"
OFF = dict(R1=False, R2=False, R3=False, W1=0, W2=False, H2B=False)     # round31 で切った AI の絞り
MINLEN, MAXLEN = F.G1_K * 4, F.G1_MAX


def switch(end=True, free=False):
    R.switch(R.BASE_N, 1)
    F.SW.update(OFF)
    F.SW["DEAD"] = True
    F.SW["END"] = end
    F.WAIT = B.WAIT0
    F.TOUCH = 10 ** 6 if free else B.TOUCH0


def pattern_rows(P, bars, end=True, free=False):
    switch(end, free)
    ev = F.run(P, F.context(P, bars, "L0"), F.LADDERS["L0"][1], 5)[0]
    return ev[ev.kind.isin(["A", "B"])].reset_index(drop=True)


def shape_rows(P, bars, end_fix=True, owner=False):
    switch(end_fix)
    b, st, ext, daily = F.context(P, bars, "L0")
    ix = F.build_index({"M5": b["M15"], "H1": bars["H1"], "H4": bars["H4"], "D": bars["D"], "W": bars["W"]})
    ix["ext"] = ext
    rows = []
    for sign in (1, -1):
        side = "long" if sign > 0 else "short"
        d = b["M15"] if sign > 0 else F.mirror(b["M15"])
        h4 = b["H4"] if sign > 0 else F.mirror(b["H4"])
        o, h, l, c, a = (d[x].astype(float).values for x in ("o", "h", "l", "c", "atr"))
        H4h, H4l, H4c = h4.h.values, h4.l.values, h4.c.values
        state = st if sign > 0 else np.array([F.FLIP[x] for x in st])
        dstate = daily if sign > 0 else np.array([F.FLIP[x] for x in daily])
        held = F.held_end(SimpleNamespace(P=P, H4_h=H4h, H4_l=H4l, H4_c=H4c, state={"H4": state}), ix)
        hi5, last5 = ix["hi5"][side], ix["last5_of_h4"]
        times, tend = b["M15"].t.values, b["M15"].end.values
        gap = np.r_[False, np.diff(times) > np.timedelta64(3, "h")]
        adj = gap | np.r_[gap[1:], False]
        sh, sl = S.pivots(h, l)
        key, L = None, -1
        for t in range(1, len(d)):
            j, jd = ix["H4"][t], ix["D"][t]
            if j < 0 or jd < 0 or not np.isfinite(a[t]) or held[j] < 0:
                key = None
                continue
            e4 = int(held[j])
            i0, window = F.start_index(H4l, e4, P.lookback, F.SW["F2"])
            start, end, e5 = H4l[i0], H4h[e4], int(hi5[e4])
            s = last5[j] + 1
            if s <= t and h[s:t + 1].max() > end:
                e5 = s + int(np.argmax(h[s:t + 1]))
                end, e4 = h[e5], j + 1
            if end_fix:
                fixed = F.true_end(P, H4h, H4l, H4c, hi5, h, last5, j, t, i0)
                if fixed is None:
                    key = None
                    continue
                i0, window, e4, e5, start, end = fixed
            if end <= start or e5 >= t:
                key = None
                continue
            if (i0, e5) != key:
                key, L = (i0, e5), e5 + 1 + int(np.argmin(l[e5 + 1:t + 1]))
            elif l[t] < l[L]:
                L = t
            ret = (end - l[L]) / (end - start)
            if dstate[jd] == "down" or t <= L or not 0 < ret <= 1:
                continue
            hit = S.detect(h, l, c, a, sh, sl, t, e5, MINLEN, MAXLEN, early_until=L, owner=owner)
            if not hit:
                continue
            wl, wh = H4l[i0:min(e4, j) + 1], H4h[i0:min(e4, j) + 1]
            part = np.minimum(wh, end) - np.maximum(wl, start)
            if e4 > j:
                part = np.r_[part, min(h[s:t + 1].max(), end) - max(l[s:t + 1].min(), start)]
            s_, b_, c1, c2, low = hit["s"], hit["b"], hit["c1"], hit["c2"], hit["low_bar"]
            su, sdn = (h[b_] - h[s_]) / (b_ - s_), (l[c2] - l[c1]) / (c2 - c1)
            neck = h[s_] + su * (t - s_)
            rv = lambda v: round(float(sign * v), 3)
            rows.append(dict(
                kind="S", side=side, i=t, time=str(pd.Timestamp(tend[t])), end_i=e5, low_i=low, low2_i=c2, test1_i=c1, neck_i=b_, brk_i=t,
                retrace=round(float(ret), 4), daily_bad=False, gap_bad=bool(adj[[L, s_, b_, c1, c2]].any()), same_bar=bool(i0 >= e4),
                one_bar=round(float(part.max() / (end - start)), 4), wave_start_h4=i0, wave_end_h4=e4, wave_start=rv(start), wave_end=rv(end),
                entry=rv(c[t]), stop3=rv(l[low] - F.STOP * a[t]), stop=rv(l[low] - F.STOP * a[t]), low=rv(l[low]), neck=rv(neck),
                g1=rv(end), g2=rv(end), form="", shape=hit["shape"], s=s_, b=b_, c1=c1, c2=c2, tu=hit["tu"], tl=hit["tl"], returns=0,
                up0=rv(h[s_]), up1=rv(neck), lo0=rv(l[c1]), lo1=rv(l[c1] + sdn * (t - c1))))
    return pd.DataFrame(rows)


def make(name, P, bars):
    if name in ("old", "end", "free"):
        return pattern_rows(P, bars, end=name != "old", free=name == "free")
    kind, ver = name.split("_")
    return shape_rows(P, bars, end_fix=ver == "end", owner=kind == "o")


if __name__ == "__main__":
    CAND.mkdir(parents=True, exist_ok=True)
    P, bars = B.load()
    for name in sys.argv[1:]:
        d = make(name, P, bars)
        d.to_pickle(CAND / f"{name}.pkl")
        print(name, "rows", len(d), flush=True)
