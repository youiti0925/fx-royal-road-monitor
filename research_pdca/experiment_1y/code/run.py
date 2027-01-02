"""実験(M230)の表を作る。王道の本番の成績ではない。期間 2022-02-11 〜 2023-01-31、USDJPY だけ(PLAN.md)。
使い方: python run.py(先に entries.py)"""
from pathlib import Path

import numpy as np
import pandas as pd

import outcome as O

STUDY = Path(__file__).resolve().parents[1]
DATA = STUDY.parents[1] / "data/ohlc/fxcm_m1"
T = STUDY / "tables"
COSTS = {"03": 0.3, "10": 1.0}                       # AI の仮定
BIG, SMALL = ("H4>M15", "H1>M15"), ("H1>M5", "M15>M5", "M15>M1", "M5>M1")


def read_m1():
    parts = []
    for year in (2022, 2023):                        # ほかの年は開かない
        d = pd.read_csv(DATA / f"USDJPY_m1_{year}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.t < O.END])                 # 読んですぐ切る
    return pd.concat(parts).sort_values("t").reset_index(drop=True)


def trades():
    m = read_m1()
    t, o, h, l, c = m.t.values, *(m[x].values for x in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    d = pd.concat([pd.read_csv(T / f"entries_{s}_window.csv", encoding="utf-8-sig").assign(size=s)
                   for s in ("big", "small")], ignore_index=True)
    d["time"] = pd.to_datetime(d.time)
    s = np.where(d.side == "long", 1, -1)
    assert (s * (d.entry - d.stop) > 0).all() and (s * (d.target - d.entry) > 0).all()
    last = c[np.searchsorted(t, d.time.values) - 1]  # 入る値段 = 直前の1分足の終値(時刻の取り違えを止める)
    d["entry_vs_close_pips"] = ((d.entry - last) / O.PIP).round(3)
    assert d.entry_vs_close_pips.abs().max() < 0.01
    out = pd.DataFrame([O.walk(t, o, h, l, r.side, r.time, r.stop, r.target) for r in d.itertuples()])
    d = pd.concat([d, out], axis=1)
    d["risk_pips"] = s * (d.entry - d.stop) / O.PIP
    d["rr"] = s * (d.target - d.entry) / (s * (d.entry - d.stop))
    for tag, cost in COSTS.items():
        got = [O.score(r.result, r.side, r.entry, r.stop, r.target, cost) for r in d.itertuples()]
        d[f"pips_{tag}"], d[f"R_{tag}"] = zip(*got)
    d["hold_min"] = (d.exit_time - d.time).dt.total_seconds() / 60
    return d


def first_per_opp(d):
    return d.sort_values("time", kind="stable").drop_duplicates(["side", "opp"])


def stats(d):
    d = d.sort_values("time", kind="stable")
    wins, losses = int((d.result == "win").sum()), int((d.result == "loss").sum())
    n = wins + losses
    lo, hi = O.wilson(wins, n)
    r = dict(entries=len(d), wins=wins, losses=losses, open=int((d.result == "open").sum()),
             win_rate=wins / n if n else np.nan, ci95_low=lo, ci95_high=hi, avg_rr_planned=d.rr.mean())
    r["breakeven_nocost"] = 1 / (1 + d.rr.mean())
    for tag, cost in COSTS.items():
        r[f"breakeven_{tag}"] = (1 + (cost / d.risk_pips).mean()) / (1 + d.rr.mean())
        r[f"avg_R_{tag}"], r[f"total_R_{tag}"] = d[f"R_{tag}"].mean(), d[f"R_{tag}"].sum(min_count=1)
        r[f"avg_pips_{tag}"], r[f"total_pips_{tag}"] = d[f"pips_{tag}"].mean(), d[f"pips_{tag}"].sum(min_count=1)
    r.update(median_hold_min=d.hold_min.median(), longest_losing_run=O.losing_run(d.result),
             median_stop_pips=d.risk_pips.median(), same_bar_loss=int(d.same_bar.sum()), gap_through_stop=int(d.gap.sum()))
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()}


def groups(d):
    """(size, method, ladder, 行)。方法どうしは足さない。"""
    for size, lads in (("big", BIG), ("small", SMALL)):
        for method in dict.fromkeys(d.source):
            for lad in lads:
                yield size, method, lad, d[(d.source == method) & (d.ladder == lad)]
            if size == "big":
                yield size, method, "大2組(同じ機会は1回)", d[(d.source == method) & d.ladder.isin(lads)]


def buckets(d):
    k27 = np.where(d.signs == 3, "3", np.where(d.signs == 2, "2", np.where(d.signs <= 1, "1以下", "対象外")))
    k27 = np.where(d.etype == "break", k27, "対象外")
    depth = pd.cut(d.last_depth, [-np.inf, .5, .618, .786, np.inf],
                   labels=["<=50", "50-61.8", "61.8-78.6", ">78.6"]).astype(object).fillna("不明")
    tilt = pd.cut(d.neck_tilt.abs().where(d.pattern == "IHS"), [-np.inf, .25, .5, 1, np.inf],
                  labels=["<=0.25", "0.25-0.5", "0.5-1.0", ">1.0"]).astype(object).fillna("対象外")
    return {"K27": pd.Series(k27, d.index), "last_wave_depth": depth,
            "neck_tilt": tilt, "entry_type": d.etype}


def main():
    d = trades()
    d.to_csv(T / "trades.csv", index=False, encoding="utf-8-sig")
    summary, splits, by_type = [], [], []
    for size, method, lad, x in groups(d):
        head = dict(size=size, method=method, ladder=lad)
        first = first_per_opp(x)
        summary.append(dict(head, **stats(first)) if len(first) else dict(head, entries=0))
        if not len(first):
            continue
        for split, lab in buckets(first).items():
            for bucket in sorted(set(lab)):
                splits.append(dict(head, split=split, bucket=bucket, **stats(first[lab == bucket])))
        for etype in sorted(set(x.etype)):
            by_type.append(dict(head, entry_type=etype, **stats(first_per_opp(x[x.etype == etype]))))
    checks = []                                      # 偏りの点検(事後に足した。決まりは変えていない)
    for size, method, lad, x in groups(d):
        f = first_per_opp(x)
        f = f[f.result != "open"]
        if not len(f):
            continue
        r = f.R_03.sort_values(ascending=False)
        row = dict(size=size, method=method, ladder=lad, closed=len(f), median_rr=f.rr.median(), max_rr=f.rr.max(),
                   total_R_03=r.sum(), total_R_03_without_best3=r.iloc[3:].sum())
        for side in ("long", "short"):
            y = f[f.side == side]
            row.update({f"{side}_n": len(y), f"{side}_wins": int((y.result == "win").sum()), f"{side}_total_R_03": y.R_03.sum()})
        checks.append(row)
    pd.DataFrame(checks).round(3).to_csv(T / "checks.csv", index=False, encoding="utf-8-sig")
    for rows, name in ((summary, "summary"), (splits, "splits"), (by_type, "entry_type_first")):
        pd.DataFrame(rows).to_csv(T / f"{name}.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 250)
    cols = ["size", "method", "ladder", "entries", "wins", "losses", "open", "win_rate", "ci95_low", "ci95_high",
            "avg_rr_planned", "breakeven_03", "breakeven_10", "avg_R_03", "total_R_03", "avg_R_10", "total_R_10",
            "total_pips_03", "total_pips_10", "median_hold_min", "longest_losing_run", "median_stop_pips"]
    print(pd.DataFrame(summary)[cols].to_csv(index=False))
    print("trades", len(d), "same_bar", int(d.same_bar.sum()), "gap", int(d.gap.sum()), "open", int((d.result == "open").sum()))


if __name__ == "__main__":
    main()
