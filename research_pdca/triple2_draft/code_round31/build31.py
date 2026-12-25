"""round31: 候補の行を作る。
python build31.py cands <名前>   名前: present base f_r1 f_r2 f_r3 f_w1 f_w2 f_h2b x_wait / s3 s2 (旗・三角・くさび)
行は判断の足までで決まる。成績は計算しない。"""
import sys

import lib31 as B
from lib31 import F, R, np, pd
import shapes31 as S

CAND = B.SCR / "cand"
OFF = dict(R1=False, R2=False, R3=False, W1=0, W2=False, H2B=False)     # AI の絞り6つを切る
CONFIGS = {"present": {}, "base": OFF, "x_wait": OFF,
           **{"f_" + k.lower(): {**OFF, k: (R.BASE_N if k == "W1" else True)} for k in OFF}}
MINLEN, MAXLEN = F.G1_K * 4, F.G1_MAX


def switch(name):
    R.switch(R.BASE_N, 1)                 # 今の版
    F.SW.update(CONFIGS.get(name.replace("_nofix", ""), OFF))
    F.SW["DEAD"] = not name.endswith("_nofix")             # round31 の直し
    F.WAIT = 10 ** 6 if name == "x_wait" else B.WAIT0      # 戻りを待つ本数を外して見る(比べる用)


def pattern_rows(name, P, bars):
    switch(name)
    ev = F.run(P, F.context(P, bars, "L0"), F.LADDERS["L0"][1], 5)[0]
    return ev[ev.kind.isin(["A", "B"])].reset_index(drop=True)


def shape_rows(P, bars, npts, filters=False):
    """big28.build の写し。違い: AI の絞り(27本待ち・大きい抜け・週の始まり・週末の隣・急な1本の波)は行に印を付けるだけで落とさない。
    押しごとの1回目は後で選ぶ。最初の抜けは、一番深い足より後の終値で数える(27本待ちを切った時の28回目の決まり)。"""
    switch("base")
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
        held = F.held_end(B_ns(P, H4h, H4l, H4c, state), ix)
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
            _, hit = S.detect(h, l, c, a, sh, sl, t, e5, end - start, MINLEN, MAXLEN, early_until=L, npts=npts, filters=filters)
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
                g1=rv(end), g2=rv(end), form="", shape=hit["shape"], s=s_, b=b_, c1=c1, c2=c2,
                up0=rv(h[s_]), up1=rv(neck), lo0=rv(l[c1]), lo1=rv(l[c1] + sdn * (t - c1))))
    return pd.DataFrame(rows)


def B_ns(P, h, l, c, state):
    from types import SimpleNamespace
    return SimpleNamespace(P=P, H4_h=h, H4_l=l, H4_c=c, state={"H4": state})


if __name__ == "__main__":
    name = sys.argv[2]
    CAND.mkdir(parents=True, exist_ok=True)
    P, bars = B.load()
    if name in ("s3", "s2"):
        d = shape_rows(P, bars, npts=int(name[1]))
    else:
        d = pattern_rows(name, P, bars)
    d.to_pickle(CAND / f"{name}.pkl")
    print(name, "rows", len(d))
