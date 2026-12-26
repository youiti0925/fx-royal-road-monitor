"""round20: python run20.py run <段> / report。勝ち負け、利確や損切りに届いたかは計算しない。どの値も判断の足まで。
T1 利確の置き方 / T2 流れをきびしく / T3 入りの決まりをゆるめる / T4 1分足の入りの下限 / T5 同じ脚の2回目の形(数だけ)。"""
import pickle
import sys

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import legwave as W

F = W.F
MONTHS = [str(m) for m in pd.period_range("2022-01", "2025-06", freq="M")]
YEARS = ("2022", "2023", "2024", "2025")
ORDER = ("S1", "S2", "S6", "S5", "S4")
NAME = {"S1": "S1 1時間足の波→5分足", "S2": "S2 30分足の波→5分足", "S6": "S6 1時間足の波→15分足",
        "S5": "S5 4時間足の波→5分足", "S4": "S4 1時間足の波→1分足"}
K = 5                      # 波の足の山谷の左右(AIの仮定)
OLD_SPAN = 250             # 参考: 利確の山を直近何本から探すか(AIの仮定。基本は期間の初めから全部)
ONE_BAR = 0.5              # T2(iii)
T4_HOURS, T4_STOP = 1.0, 10.0
RULES = {"r19": {}, "pic": {"w1": 12, "r2": False}, "w12": {"w1": 12}, "third": {"third": False}, "t3": {"w1": 12, "third": False}}
# 版: (名前, 入りの決まり, chosen20 の引数)
B = dict(target="c", up=True, one=True)
VARIANTS = [
    ("PIC19", "19回目の絵の組(1.5倍・流れの強さ)", "pic", dict(rr=1.5, strong=True)),
    ("R19", "土台: 19回目の基本(利確=脚の端、2倍)", "r19", {}),
    ("T1b", "T1(b) 利確=型の値幅", "r19", dict(target="b")),
    ("T1c", "T1(c) 利確=近い強い線", "r19", dict(target="c")),
    ("T1ab", "T1 (a)と(b)の遠い方", "r19", dict(target="ab")),
    ("T2i", "T2(i) 上の足も同じ向き", "r19", dict(up=True)),
    ("T2ii", "T2(ii) 山3つ・谷3つが続けて上げ(下げ)", "r19", dict(three=True)),
    ("T2iii", "T2(iii) 急な1本の脚は使わない", "r19", dict(one=True)),
    ("T2i_iii", "T2 (i)+(iii)", "r19", dict(up=True, one=True)),
    ("T2all", "T2 (i)+(ii)+(iii)", "r19", dict(up=True, one=True, three=True)),
    ("T3w", "T3 待つ12本", "w12", {}),
    ("T3t", "T3 左の試しの決まりを外す", "third", {}),
    ("T3", "T3 両方", "t3", {}),
    ("T4", "T4 1時間以上・損切り10pips以上", "r19", dict(t4=True)),
    ("BASE20", "BASE20 = T1(c)+T2(i)(iii)+T3", "t3", B),
    ("BASE20ii", "BASE20 + T2(ii)", "t3", dict(B, three=True)),
    ("B20_a", "参考: BASE20の利確を脚の端に", "t3", dict(B, target="a")),
    ("B20_b", "参考: BASE20の利確を型の値幅に", "t3", dict(B, target="b")),
    ("B20_ab", "参考: BASE20の利確を(a)(b)の遠い方に", "t3", dict(B, target="ab")),
    ("B20_old", "参考: BASE20の利確の山を直近250本から", "t3", dict(B, target="c250")),
    ("B20_noT2", "参考: BASE20から流れの2つを外す", "t3", dict(target="c")),
    ("B20_T4", "参考: BASE20+T4", "t3", dict(B, t4=True)),
]
VLABEL = {k: v for k, v, _, _ in VARIANTS}


def extra(L, ev):
    """入りの行に、判断の足までで決まる印と利確の候補を足す。"""
    if not len(ev):
        return ev
    C = L.C
    piv = {s: np.nonzero(F.pivot_flags(L.D[s].wh, L.D[s].wl, K)[0])[0] for s in (1, -1)}
    uend = C.U.end.values
    rows = []
    for r in ev.itertuples():
        s = 1 if r.side == "long" else -1
        D = L.D[s]
        t, j, i0, e5, low = r.i, r.j, r.start_i, r.end_i, r.low_i
        entry, neck, end = s * r.entry, s * r.neck, D.h[e5]
        ju = int(np.searchsorted(uend, D.tend[t], side="right")) - 1
        up_same = bool(ju >= 0 and s * W.trend_of(C.zu[ju])[0] == 1)
        snap = C.zw[j] if s > 0 else W.mirror_snap(C.zw[j])
        hs = [p[2] for p in snap if p[0] == "H"][-3:]
        ls = [p[2] for p in snap if p[0] == "L"][-3:]
        three = bool(len(hs) == 3 and len(ls) == 3 and hs[0] < hs[1] < hs[2] and ls[0] < ls[1] < ls[2])
        # 脚(始まりの足〜端の足)を波の足ごとに分けて、一番大きい1本の割合
        w = np.searchsorted(D.wt, D.times[i0:e5 + 1], side="right")
        cut = np.r_[0, np.nonzero(np.diff(w))[0] + 1]
        tall1 = np.maximum.reduceat(D.h[i0:e5 + 1], cut) - np.minimum.reduceat(D.l[i0:e5 + 1], cut)
        share = float(tall1.max() / (end - D.wl[r.start_p]))
        b = neck + (neck - D.l[low])
        tg = {}
        for key, span in (("c", None), ("c250", OLD_SPAN)):
            p = piv[s]
            p = p[(p <= j - K) & (D.wh[p] > entry) & (p >= (0 if span is None else j - span))]
            lv, at = end, -1
            if len(p):
                best = int(p[np.argmin(D.wh[p])])
                if D.wh[best] < end:
                    lv, at = D.wh[best], best
            tg[key], tg[key + "_at"] = round(float(s * lv), 3), at
        rows.append(dict(up_same=up_same, three=three, one_share=round(share, 3), tg_a=r.g1, tg_b=round(float(s * b), 3),
                         tg_c=tg["c"], c_at=tg["c_at"], tg_c250=tg["c250"], c250_at=tg["c250_at"]))
    out = pd.concat([ev.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    sg = np.where(out.side == "long", 1, -1)
    out["tg_ab"] = np.where(sg * (out.tg_b - out.tg_a) > 0, out.tg_b, out.tg_a)
    return out


def chosen20(ev, target="a", rr=2.0, up=False, three=False, one=False, strong=False, t4=False):
    """round19 の chosen(帯38.2〜61.8%、損切りを先に越えた物と週末のすきまは使わない)に、利確と流れの切り替えを足した物。
    g1 と rr1 と target_pips は選んだ利確で入れ直す。"""
    if not len(ev):
        return ev.assign(scene=[])
    lo, hi = W.ZONES["base"]
    m = ev.tall & ev.trend & (ev.retrace >= lo) & (ev.retrace <= hi) & ~ev.gap_bad & ~ev.hole
    if up:
        m &= ev.up_same
    if three:
        m &= ev.three
    if one:
        m &= ~(ev.one_share > ONE_BAR)
    if strong:
        m &= ev.strong
    d = ev[m].sort_values(["i", "side", "kind"]).drop_duplicates(["side", "start_p", "end_i", "kind"])
    sg = np.where(d.side == "long", 1, -1)
    g = d["tg_" + target]
    d = d.assign(g1=g, target_at=d[target + "_at"] if target in ("c", "c250") else -1,
                 target_pips=((g - d.entry) * sg * 100).round(1), rr1=((g - d.entry) / (d.entry - d.stop)).round(3))
    if rr:
        d = d[d.rr1 >= rr - 1e-9]
    if t4:
        d = d[(d.hours >= T4_HOURS - 1e-9) & (d.stop_pips >= T4_STOP - 1e-9)]
    d = d.drop_duplicates(["i", "side"]).reset_index(drop=True)
    d.insert(0, "scene", d.groupby(["side", "start_p"], sort=False).ngroup() + 1)
    return d


def second_shapes(L, d):
    """T5: 1回目の入りの後、同じ脚(同じ始まり)の帯の中で、もう1つ別の形ができて BASE20 の決まりを通った数。
    数だけを返す(どの場面かは残さない。1回目の利確・損切りに届いたかは見ない)。"""
    first = W.firsts(d)
    n_any, n_rr = 0, 0
    lo, hi = W.ZONES["base"]
    for r in first.itertuples():
        s = 1 if r.side == "long" else -1
        D, i1 = L.D[s], r.i
        found, last_t, done = [], i1, set()
        for seg, t, j, p, i0, e5, L_, tall, trend, strong, ret in L.recs[s]:
            if p != r.start_p or t <= last_t or not (tall and trend):
                continue
            a0 = max(last_t, e5)
            if t <= a0 + 1:
                continue
            low = a0 + 1 + int(np.argmin(D.l[a0 + 1:t + 1]))
            retr = (D.h[e5] - D.l[low]) / (D.h[e5] - D.wl[p])
            if not (lo <= retr <= hi):
                continue
            g = W.geometry(D, low, a0, t)
            if g is None or not g[6]:
                continue
            neck, nb, q, p1, form = g[:5]
            if p1 <= last_t or (e5, nb, p1) in done:
                continue
            if not (D.c[t] >= neck + W.BRK * D.a[t] and W.G1 <= t - p1 <= W.G1_MAX and t - low >= 12):
                continue
            if np.nanmax(np.r_[(D.c - W.BRK * D.a)[nb + 1:t], -np.inf]) >= neck:       # 最初の抜けだけ
                continue
            if D.h[t] - D.l[t] > W.R2_RANGE * D.a[t - 1] or D.c[t] - neck > W.R2_BEYOND * D.a[t - 1]:
                continue                                                            # 大きい足はすぐ入らない
            if D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= W.R3_WAIT:
                continue
            stop = (D.l[q] if form == "hs" else D.l[low]) - W.STOP * D.a[t]
            if D.l[q + 1:t + 1].min() <= stop or D.adj[[low, nb, q, p1]].any():
                continue
            row = dict(side=r.side, i=t, j=j, start_i=i0, end_i=e5, low_i=low, start_p=p, entry=s * D.c[t], neck=s * neck,
                       g1=s * D.h[e5], stop=s * stop)
            x = extra(L, pd.DataFrame([row])).iloc[0]
            if not (x.up_same and x.one_share <= ONE_BAR):
                continue
            done.add((e5, nb, p1))
            ok = (s * (x.tg_c - x.entry)) / (s * (x.entry - x.stop)) >= 2.0 - 1e-9
            found.append(ok)
            last_t = t
        n_any += len(found)
        n_rr += sum(found)
    return dict(scenes=len(first), later_shapes=n_any, later_shapes_rr2=int(n_rr))


def pkl(name):
    return F.CACHE / f"res20_{name}.pkl"


def build(name, keys=None, bars=None):
    P = F.params()
    L = W.Ladder(P, bars or F.all_bars(P), name)
    ev = {k: extra(L, L.events(RULES[k])) for k in (keys or RULES)}
    return L, ev


def run(name):
    L, ev = build(name)
    res, cand = {}, {}
    for key, _, rules, opt in VARIANTS:
        res[key] = chosen20(ev[rules], **opt)
    for ctx, rules, opt in (("R19", "r19", {}), ("BASE20", "t3", dict(up=True, one=True))):
        for tg in ("a", "b", "c", "ab"):
            cand[ctx, tg] = (chosen20(ev[rules], target=tg, rr=None, **opt), chosen20(ev[rules], target=tg, **opt))
    t5 = second_shapes(L, res["BASE20"])
    with open(pkl(name), "wb") as f:
        pickle.dump(dict(res=res, cand=cand, t5=t5), f)
    old = pd.read_csv(W.OUT.parent / "round19" / f"scenes_{name}.csv", encoding="utf-8-sig")
    for mine, theirs in (("R19", "BASE"), ("PIC19", "PIC")):
        o = old[old.variant == theirs].reset_index(drop=True)
        d = res[mine]
        same = len(o) == len(d) and all((o[c].values == d[c].values).all() for c in ("side", "i", "entry", "stop", "g1", "start_p"))
        assert same, ("19回目と違う", name, mine, len(o), len(d))
    print(name, {k: len(W.firsts(v)) for k, v in res.items()}, t5, "19回目の行と同じ: OK", flush=True)


def load(name):
    with open(pkl(name), "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    W.OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "run":
        run(sys.argv[2])
    elif sys.argv[1] == "report":
        import report20
        report20.main()
