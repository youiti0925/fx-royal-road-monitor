"""1分足で入る小さい波の表(回数・損の幅の余地・型の大きさ・大きい足の場面との重なり)。勝ち負けは計算しない。
使い方: python m1report.py (先に m1scan.py)"""
from base import *
import numpy as np
import m1scan as M

TB = HERE / "tables"
mk = M.market_m1()
DAYS = 873


def day_of(t):
    ny = pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    return ny.floor("1D")


b = pd.DatetimeIndex(mk.bars("M5").t)
bd = day_of(b[b >= D.COUNT_FROM])
days = pd.DatetimeIndex(sorted(set(bd[bd.weekday < 5])))
assert len(days) == DAYS
NECK = {"now": "今の首の決まり", "afterR": "首より先は右の底の後だけ許す"}


def load(neck):
    a = pd.read_pickle(CACHE / f"m1d_M15_{neck}.pkl")
    b_ = pd.read_pickle(CACHE / f"m1d_M5_{neck}.pkl")
    return {"15分→1分": ([a], "M15"), "5分→1分": ([b_], "M5"), "2組を合わせて": ([a, b_], "M15")}


def legs(d, htf):
    """上の足の向きが続く間を1本の流れとする。2組を合わせる時は15分足の向き。"""
    H = mk.bars(htf)
    st = mk.state(htf, S.P["kd"])[0]
    run_id = np.cumsum(np.r_[True, np.diff(st) != 0])
    j = np.searchsorted(H.end, pd.to_datetime(d.time).values.astype("datetime64[ns]"), side="right") - 1
    return d.assign(leg=run_id[j]).sort_values("time", kind="stable").drop_duplicates(["side", "leg"])


def units(d, htf):
    s = d.sort_values("time", kind="stable")
    return {"入り": s, "機会": s.drop_duplicates(["side", "opp"]), "押しごと最初の1回": T.firsts(s), "流れごと1回": legs(s, htf)}


def share(x):
    n = pd.Series(1, index=day_of(pd.to_datetime(x.time))).groupby(level=0).size().reindex(days, fill_value=0)
    return {f"days_{k}": round(float(v), 3) for k, v in zip(("0", "1", "2", "3plus"),
            ((n == 0).mean(), (n == 1).mean(), (n == 2).mean(), (n >= 3).mean()))}


def save(rows, name):
    d = pd.DataFrame(rows).assign(owner_goal=GOAL)
    d.to_csv(TB / name, index=False, encoding="utf-8-sig")
    print(name)
    print(d.drop(columns="owner_goal").to_string(index=False))


counts, stops, th, hours, shapes, nest = [], [], [], [], [], []
big = {}
for name, lads in (("5分足で入る一覧", (("H1", "M5"), ("M15", "M5"))), ("15分足で入る一覧", (("H4", "M15"), ("H1", "M15")))):
    fr = [pd.read_pickle(CACHE / f"{h}_{'base' if l == 'M5' else 'M15_base'}.pkl") for h, l in lads]
    big[name] = total(fr, FLAG)
big["どちらか"] = pd.concat(list(big.values()), ignore_index=True)
for neck, nlabel in NECK.items():
    for frame, (fr, htf) in load(neck).items():
        for mname, ms in (("反転+線", NOFLAG), ("反転+線+旗", FLAG)):
            d = total(fr, ms)
            for uname, x in units(d, htf).items():
                counts.append(dict(neck=nlabel, frame=frame, methods=mname, unit=uname, count=len(x),
                                   per_day=round(len(x) / DAYS, 3), **share(x)))
        d = total(fr, NOFLAG)
        r = d.stop_over_spread
        row = dict(neck=nlabel, frame=frame, entries=len(d), spread_zero_or_less=int((d.spread_pips <= 0).sum()))
        for col, x in (("stop_pips", d.stop_pips), ("spread_pips", d.spread_pips), ("stop_over_spread", r.dropna())):
            for q in (0.1, 0.25, 0.5, 0.75, 0.9):
                row[f"{col}_p{int(q * 100)}"] = round(float(x.quantile(q)), 2)
        stops.append(row)
        for k in (0, 5, 10, 15):
            y = d if not k else d[d.stop_over_spread >= k]
            for uname, x in units(y, htf).items():
                th.append(dict(neck=nlabel, frame=frame, reading="しぼらない" if not k else f"損の幅が差の{k}倍以上(読み)",
                               unit=uname, count=len(x), per_day=round(len(x) / DAYS, 3), **share(x)))
        h = (pd.to_datetime(d.time) + pd.Timedelta(hours=9)).dt.hour
        for hh in range(24):
            y = d[h == hh]
            o = y.drop_duplicates(["side", "opp"])
            hours.append(dict(neck=nlabel, frame=frame, hour_jst=hh, entries=len(y), opportunities=len(o),
                              median_stop_pips=round(float(y.stop_pips.median()), 2), median_spread_pips=round(float(y.spread_pips.median()), 2),
                              median_stop_over_spread=round(float(y.stop_over_spread.median()), 1),
                              **{f"opp_per_day_ge{k}x": round(len(y[y.stop_over_spread >= k].drop_duplicates(['side', 'opp'])) / DAYS, 3)
                                 for k in (5, 10, 15)}))
        # 型の大きさ(反転の型と旗。線に戻る方法は型が無い)
        d = total(fr, FLAG)
        x = d[d.method != "line_htf"].copy()
        x["atr"] = np.nan
        for lad in x.ladder.unique():
            L = mk.bars(lad.split(">")[1])
            m = x.ladder == lad
            x.loc[m, "atr"] = L.a[x.loc[m, "i"].astype(int)]
        x["bars"] = x.break_i - x.p_A + 1
        x["height_atr"] = (x.target_height - x.line).abs() / x.atr
        for kind, y in (("反転の型", x[x.method == "reversal"]), ("旗・三角", x[x.method == "cont_pull"])):
            for col in ("bars", "height_atr", "shape_over_pull"):
                v = y[col].dropna()
                if len(v):
                    shapes.append(dict(neck=nlabel, frame=frame, shape=kind, measure=col, n=len(v),
                                       **{f"p{int(q * 100)}": round(float(v.quantile(q)), 2) for q in (0.1, 0.25, 0.5, 0.75, 0.9)}))
        # 大きい足の場面との重なり(機会ごとに最初の入り)
        o = d.sort_values("time", kind="stable").drop_duplicates(["side", "opp"])
        T1, top1, opp1 = pd.to_datetime(o.time).values, pd.to_datetime(o.top_time).values, pd.to_datetime(o.opp).values
        for bname, g in big.items():
            cat = np.full(len(o), "どれにも重ならない", dtype=object)
            same = np.zeros(len(o), bool)
            for side in ("long", "short"):
                gg = g[g.side == side]
                T2, top2, opp2 = pd.to_datetime(gg.time).values, pd.to_datetime(gg.top_time).values, pd.to_datetime(gg.opp).values
                for i in np.nonzero(o.side.values == side)[0]:
                    before = (T2 <= T1[i]) & (opp2 >= top1[i])                       # その時に分かっている
                    after = (T2 > T1[i]) & (top2 <= T1[i]) & (opp1[i] >= top2)       # 後から見て分かる
                    same[i] = bool((opp2 == opp1[i]).any())
                    if before.any():
                        cat[i] = "先に大きい足の場面があった(その時に分かる)"
                    elif after.any():
                        cat[i] = "同じ押しで後から大きい足の場面(後から見た数。条件に使えない)"
            for c in ("先に大きい足の場面があった(その時に分かる)", "同じ押しで後から大きい足の場面(後から見た数。条件に使えない)", "どれにも重ならない"):
                nest.append(dict(neck=nlabel, frame=frame, against=bname, category=c, opportunities=int((cat == c).sum()),
                                 share=round(float((cat == c).mean()), 3), of=len(o), same_bottom_minute=int(same.sum())))
save(counts, "m1_counts.csv")
save(stops, "m1_stop_room.csv")
save(th, "m1_thresholds.csv")
pd.DataFrame(hours).assign(owner_goal=GOAL).to_csv(TB / "m1_hours_jst.csv", index=False, encoding="utf-8-sig")
save(shapes, "m1_shape_size.csv")
save(nest, "m1_nesting.csv")
x = pd.DataFrame(hours)
print(x[(x.frame == "15分→1分") & (x.neck == NECK["now"])].drop(columns=["neck", "frame"]).to_string(index=False))
