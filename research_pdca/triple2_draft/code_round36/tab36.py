"""数の表。勝ち負け・その後の値動きは計算しない。  python tab36.py"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import lib36 as L

Q = L.Q
MON = pd.period_range("2022-01", "2025-06", freq="M")
MAIN, M1 = ("S1", "S6"), ("S4",)


def load(kind):
    return {n: pd.read_pickle(L.SCR / f"rows_{kind}_{n}.pkl") for n in ("S1", "S6", "S4")}


def stat(d):
    o = dict(scenes=len(d), independent=L.independent(d))
    o["per_month"] = round(len(d) / 42, 2)
    o["per_year"] = round(len(d) / 3.5, 1)
    o["indep_per_month"] = round(o["independent"] / 42, 2)
    if not len(d):
        o.update(zero_months=42, buy=0, sell=0, breaks=0, returns=0)
        return o
    sp, st, tg = L.spread(d.time), d.stop_pips.values, d.target_pips.values
    o.update(zero_months=42 - pd.to_datetime(d.time).dt.to_period("M").nunique(), buy=int((d.side == "long").sum()),
             sell=int((d.side == "short").sum()), stop_med=round(float(np.median(st)), 1), target_med=round(float(np.median(tg)), 1),
             breaks=int((d.etype == "抜け").sum()), returns=int((d.etype == "戻り").sum()),
             spread_med=round(float(np.median(sp)), 2), still_2x_after_spread=int(((tg - sp) >= 2 * (st + sp) - 1e-6).sum()),
             stop_under5=int((st < 5).sum()), age_med=round(float(d.age_bars[d.etype == "戻り"].median()), 0) if (d.etype == "戻り").any() else 0,
             age_max=int(d.age_bars.max()), line_broken3=int((d.line_breaks >= 3).sum()))
    return o


def sel(data, lads, zone="z38", same4=True, wave="whole", kind="wave", h1="none", confirm=False, ret="ret", required=True, wait=True, one=True):
    req = dict(same4=same4, wave=wave, h1=h1, confirm=confirm) if required else None
    return L.select(L.pick(data, lads, kind, zone, req, wait, ret), one)


if __name__ == "__main__":
    data = {k: load(k) for k in ("whole", "leg", "w1000")}
    rows = []
    for wave, vn in (("whole", "主: 底からの上げ全部"), ("leg", "別: 最後の上げだけ")):
        for lads, ln in ((MAIN, "5分・15分足"), (M1, "1分足")):
            def add(stage, up, zone, **kw):
                rows.append(dict(version=vn, entry=ln, stage=stage, upper=up, zone=zone, **stat(sel(data[wave], lads, wave=wave, zone=zone, **kw))))
            add("決まりを掛ける前(抜け+戻り)", "問わない", "z38", required=False, wait=False)
            for same, up in ((True, "4時間足も同じ向き"), (False, "4時間足が逆でない")):
                for zone in ("z38", "z50", "z786"):
                    add("必須の後", up, zone, same4=same)
                    add("必須+大きい確認の足(K42)", up, zone, same4=same, confirm=True)
    t = pd.DataFrame(rows)
    t.to_csv(L.OUT / "table.csv", index=False, encoding="utf-8-sig")
    cols = ["version", "entry", "stage", "upper", "zone", "scenes", "independent", "per_month", "per_year", "zero_months", "buy", "sell",
            "stop_med", "target_med", "breaks", "returns", "still_2x_after_spread"]
    print(t[cols].to_string(index=False))

    # 読みを1つずつ変えた場合
    sens = []
    for lads, ln in ((MAIN, "5分・15分足"), (M1, "1分足")):
        for same, up in ((True, "4時間足も同じ向き"), (False, "4時間足が逆でない")):
            base = dict(same4=same)
            for label, kw, src, wave in (
                    ("今回の読み", {}, "whole", "whole"),
                    ("戻り: 前回の数え方(離れなくてもよい)", dict(ret="old"), "whole", "whole"),
                    ("戻りを入れない", dict(ret=None), "whole", "whole"),
                    ("同じ足の抜けと戻りを2回と数える", dict(one=False), "whole", "whole"),
                    ("抜けは次の足を待たない", dict(wait=False), "whole", "whole"),
                    ("1時間足の直近の山谷も同じ向き(前回の決まり)", dict(h1="zig"), "whole", "whole"),
                    ("売りだけ1時間足も下向きの時", dict(h1="sell_push"), "whole", "whole"),
                    ("始まりを1000本で探す", {}, "w1000", "whole"),
                    ("利確は手前の1時間足の山", dict(kind="swing"), "whole", "whole"),
                    ("別の版(最後の上げ)・戻り前回の数え方", dict(ret="old"), "leg", "leg")):
                sens.append(dict(entry=ln, upper=up, reading=label, **stat(sel(data[src], lads, wave=wave, **base, **kw))))
    s = pd.DataFrame(sens)
    s.to_csv(L.OUT / "readings.csv", index=False, encoding="utf-8-sig")
    print(s[["entry", "upper", "reading", "scenes", "independent", "breaks", "returns", "zero_months", "buy", "sell", "stop_med",
             "still_2x_after_spread", "age_med", "age_max", "line_broken3"]].to_string(index=False))

    # 場面の一覧と月ごと
    months = {}
    for wave, vn in (("whole", "main"), ("leg", "leg")):
        for lads, ln in ((MAIN, "m5"), (M1, "m1")):
            for same, up in ((True, "4hsame"), (False, "4hnotopp")):
                d = sel(data[wave], lads, wave=wave, same4=same)
                if len(d):
                    sp = L.spread(d.time)
                    x = Q.table_out(d)
                    x["spread_pips"] = np.round(sp, 2)
                    x["still_2x_after_spread"] = (d.target_pips.values - sp) >= 2 * (d.stop_pips.values + sp) - 1e-6
                else:
                    x = d
                x.to_csv(L.OUT / f"scenes_{vn}_{ln}_{up}.csv", index=False, encoding="utf-8-sig")
                months[f"{vn}_{ln}_{up}"] = pd.to_datetime(d.time).dt.to_period("M").value_counts().reindex(MON, fill_value=0)
    pd.DataFrame(months, index=MON).to_csv(L.OUT / "monthly.csv", encoding="utf-8-sig")
