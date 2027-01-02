"""回数の表を作る。勝ち負け・後で届いたかは計算しない。使い方: python run.py main sens small pairs (省くと全部)。1プロセス。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import zoom as Z

OUT = Z.ZOOM / "tables"
GATES = (("型がそろった全部", lambda d: d),
         ("1:2以上(利確A=型の高さ)", lambda d: d[d.rr_height >= 2]),
         ("1:2以上(利確B=近い山谷)", lambda d: d[d.rr_near >= 2]),
         ("1:2以上(AかB)", lambda d: d[(d.rr_height >= 2) | (d.rr_near >= 2)]),
         ("1:2以上(AもBも)", lambda d: d[(d.rr_height >= 2) & (d.rr_near >= 2)]),
         ("参考:1:2以上(直近の高値・安値)", lambda d: d[d.rr_top >= 2]))


def count(d, days, **label):
    n, o = len(d), Z.opportunities(d)
    return dict(**label, entries=n, opportunities=o, entries_per_day=round(n / days, 3), opp_per_day=round(o / days, 3),
                entries_per_week=round(n / days * 5, 2), opp_per_week=round(o / days * 5, 2), trading_days=days)


def table(d, days, pairs, **extra):
    rows = []
    groups = [(f"{h}>{l}", d[d.ladder == f"{h}>{l}"]) for h, l in pairs] + [("合わせて(同じ機会は1つ)", d)]
    for name, g in groups:
        for gate, f in GATES:
            x = f(g)
            for etype, y in (("①抜け", x[x.etype == 1]), ("②戻り", x[x.etype == 2]), ("①②", x)):
                rows.append(count(y, days, **extra, ladder=name, gate=gate, entry=etype))
    return pd.DataFrame(rows)


def check(mk, d):
    """数えた行を、足の配列から別に確かめる: 抜けの足が線を越えた、次の足が続いた、型の底が割れていない、損切りに未到達。"""
    bad = dict(rows=len(d), not_crossed=0, no_next_bar=0, pattern_broken=0, stop_traded=0, wrong_direction=0, entry_beyond_stop=0)
    for r in d.itertuples():
        htf, ltf = r.ladder.split(">")
        s = 1 if r.side == "long" else -1
        L = Z.mirror(mk.bars(ltf), s)
        t, e, R = r.break_i, r.i, int(r.p_R)
        if r.pattern == "DB":
            line = lambda i: L.h[int(r.p_N)]
        else:
            a, b = int(r.p_N), int(r.p_N2)
            line = lambda i: L.h[a] + (L.h[b] - L.h[a]) / (b - a) * (i - a)
        bad["not_crossed"] += not (L.c[t] > line(t) + Z.P["margin"] * L.a[t] and L.c[t - 1] <= line(t - 1) + Z.P["margin"] * L.a[t - 1])
        if r.etype == 1:
            bad["no_next_bar"] += not (e == t + 1 and L.c[e] > L.c[t] and L.c[e] > L.o[e])
        floor = L.l[int(r.p_Hd)] if r.pattern == "IHS" else min(L.l[int(r.p_A)], L.l[R])
        bad["pattern_broken"] += bool((L.l[R:e + 1] < floor).any())
        bad["stop_traded"] += bool((L.l[R + 1:e + 1] <= s * r.stop).any())
        bad["entry_beyond_stop"] += not s * r.entry > s * r.stop
        H = mk.bars(htf)
        j = int(np.searchsorted(H.end, L.end[e], side="right")) - 1
        bad["wrong_direction"] += int(mk.state(htf, Z.P["kd"])[0][j] != s)
    return bad


def band(d, pairs):
    """フィボは条件にしない。上の足の波の戻りが、今の作りの帯(0.382〜0.618)の外だった入りの数。"""
    rows = []
    for gate, f in GATES[:4]:
        for name, g in [(f"{h}>{l}", d[d.ladder == f"{h}>{l}"]) for h, l in pairs] + [("合わせて", d)]:
            x = f(g)
            for col, wave in (("retrace_big", "大きい波(上の足250本の底から)"), ("retrace_last", "最後の上げ(下げ)だけ")):
                v = x[col]
                inside = x[(v >= 0.382) & (v <= 0.618)]
                out = x[~x.index.isin(inside.index)]
                rows.append(dict(gate=gate, ladder=name, wave=wave, entries=len(x), inside=len(inside), shallower=int((v < 0.382).sum()),
                                 deeper=int((v > 0.618).sum()), unknown=int(v.isna().sum()), thrown_away=len(out),
                                 opp_all=Z.opportunities(x), opp_inside=Z.opportunities(inside), median_retrace=round(float(v.median()), 3)))
    return pd.DataFrame(rows)


def extra_counts(d, days):
    """型の見た目で足せる条件は足さず、数だけ見せる。"""
    rows = []
    for name, x in (("下の足のダウも同じ向き(スライド20)", d[d.ltf_dow_same == 1]),
                    ("首の線がほぼ水平(首2点の差 ATR0.5以内。二番底は全部水平)", d[d.neck_slope_atr.abs() <= 0.5]),
                    ("首2点の差 ATR1以内", d[d.neck_slope_atr.abs() <= 1]),
                    ("首2点の差 ATR2以内", d[d.neck_slope_atr.abs() <= 2]),
                    ("押しが上の足で2本以上", d[d.htf_bars_since_top >= 2]),
                    ("押しが上の足で3本以上", d[d.htf_bars_since_top >= 3]),
                    ("全部", d)):
        for gate, f in (GATES[0], GATES[3]):
            rows.append(count(f(x), days, subset=name, gate=gate))
    return pd.DataFrame(rows)


def main_tables(mk, days):
    d = Z.find(mk, Z.MAIN)
    d.to_csv(OUT / "entries_main.csv", index=False)
    table(d, days, Z.MAIN).to_csv(OUT / "counts_main.csv", index=False)
    band(d, Z.MAIN).to_csv(OUT / "band.csv", index=False)
    extra_counts(d, days).to_csv(OUT / "extra_counts.csv", index=False)
    pd.DataFrame([check(mk, d)]).to_csv(OUT / "check_main.csv", index=False)
    by = []
    for keys, x in d.groupby(["ladder", "side", "etype", "pattern"]):
        by.append(count(x, days, ladder=keys[0], side=keys[1], etype=keys[2], pattern=keys[3]))
    pd.DataFrame(by).to_csv(OUT / "counts_by_pattern.csv", index=False)
    per = d.groupby(["side", "opp"]).size()
    per.value_counts().sort_index().rename_axis("entries_in_one_opportunity").rename("opportunities").to_csv(OUT / "per_opportunity.csv")
    c = Z.find(mk, Z.MAIN, kind="cont")
    c.to_csv(OUT / "entries_continuation.csv", index=False)
    table(c, days, Z.MAIN).to_csv(OUT / "counts_continuation.csv", index=False)


SENS = dict(kp=[2, 5], tol=[0.3, 1.0], head=[0.0, 1.0], margin=[0.0, 0.5], nextbar=[0], gap=[0, 2, 3, 5], atlow=[0], rswing=[0],
            ext=[0.5, 2.0, 1e9], top=["trend"], buf=[0.0, 0.3, 1.0], away=[0.0, 0.5], touch=[0.0, 0.5, 1.0], near=[50, 250], kd=[3, 10])


def sens(mk, days):
    rows = []
    for key, values in [(None, [None])] + list(SENS.items()):
        for v in values:
            d = Z.find(mk, Z.MAIN, {} if key is None else {key: v})
            for gate, f in GATES[:4]:
                x = f(d)
                rows.append(count(x, days, param=key or "基準", value="" if v is None else v, gate=gate,
                                  e1=int((x.etype == 1).sum()), e2=int((x.etype == 2).sum()),
                                  db=int((x.pattern == "DB").sum()), ihs=int((x.pattern == "IHS").sum())))
            print(key, v, len(d), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "sensitivity.csv", index=False)


def small(mk, days):
    d = Z.find(mk, Z.SMALL)
    d.to_csv(OUT / "entries_small.csv", index=False)
    table(d, days, Z.SMALL).to_csv(OUT / "counts_small.csv", index=False)
    pd.DataFrame([check(mk, d)]).to_csv(OUT / "check_small.csv", index=False)
    print("small", len(d), flush=True)
    c = Z.find(mk, Z.SMALL, kind="cont")
    table(c, days, Z.SMALL).to_csv(OUT / "counts_small_continuation.csv", index=False)


def pairs():
    rows = []
    for pair in ("EURJPY", "EURUSD", "GBPUSD", "AUDUSD"):
        mk = Z.Market(pair)
        d, days = Z.find(mk, Z.MAIN), mk.trading_days()
        for gate, f in GATES[:4]:
            rows.append(count(f(d), days, pair=pair, note="所有者に確認中(ほかの通貨を見てよいか)", ladder="H4>M15とH1>M15を合わせて", gate=gate))
        print(pair, len(d), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "counts_other_pairs.csv", index=False)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    what = sys.argv[1:] or ["main", "sens", "pairs", "small"]
    if set(what) & {"main", "sens", "small"}:
        mk = Z.Market()
        days = mk.trading_days()
        for name, fn in (("main", main_tables), ("sens", sens), ("small", small)):
            if name in what:
                fn(mk, days)
                print("done", name, flush=True)
    if "pairs" in what:
        pairs()
        print("done pairs", flush=True)
