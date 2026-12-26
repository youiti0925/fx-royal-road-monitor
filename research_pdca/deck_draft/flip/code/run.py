"""回数を数えるだけ。成績は計算しない。 使い方: python run.py main | vary | pairs"""
import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import data
import find as F

OUT = Path(__file__).resolve().parents[1] / "tables"
LADDERS = {"big": ("H4", "M15"), "small": ("H1", "M5")}
NAMES = {"a": "a_role_reversal", "b": "b_granville3", "c": "c_bandwalk_dow"}


def count_row(rows, funnel, bars):
    n, o = len(rows), F.opportunities(rows)
    pip = 0.01 if not rows or rows[0]["price"] > 20 else 0.0001
    sd = np.array([abs(r["price"] - r["stop"]) / pip for r in rows])
    td = np.array([abs(r["target"] - r["price"]) / pip for r in rows])
    extra = dict(median_stop_pips=round(float(np.median(sd)), 1) if n else "", median_target_pips=round(float(np.median(td)), 1) if n else "",
                 median_rr=round(float(np.median([r["rr"] for r in rows])), 2) if n else "",
                 stop_under_10pips=int((sd < 10).sum()),
                 opp_by_higher_low=len({(r["side"], r["higher_pullback_low_time"]) for r in rows}))
    return dict(found=funnel["found"], higher_tf_ok=funnel["higher_ok"], target_found=funnel["target_found"],
                entries=n, opportunities=o, entries_per_day=round(n / bars["days"], 3), opp_per_day=round(o / bars["days"], 3),
                entries_per_week=round(n / bars["weeks"], 2), opp_per_week=round(o / bars["weeks"], 2), **extra)


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def check(L, type_, rows, p):
    """数えた行を、もう一度別に確かめる。1つでも外れたら止まる。"""
    for r in rows:
        A = L.arr["E", r["_s"]]
        i, s = r["_i"], r["_s"]
        stop, price = s * r["stop"], s * r["price"]
        eps = 2e-5
        assert stop < price and A.l[r["_low"]:i + 1].min() > stop - eps, ("損切りに触れている", type_, r["decision_time"])
        assert L.hdir_at[i] == s
        if type_ == "a":
            b, line = r["_brk"], s * r["line"]
            a = A.a[b]
            assert A.c[b - 1] <= line + p["brk"] * a + eps and A.c[b] > line + p["brk"] * a - eps, ("抜けの足が線を越えていない", r)
            assert not (A.c[r["_first"]:b] > line + p["brk"] * a + eps).any(), ("線はもう抜けていた", r)
            assert not (A.c[b + 1:i + 1] < line - p["brk"] * A.a[b + 1:i + 1] - eps).any(), ("線が割れている", r)
            assert A.c[b + 1] > A.c[b] and b < r["_touch1"] <= i


def main():
    bars = data.build("USDJPY", ["M5", "M15", "H1", "H4"])
    out = []
    for lname, (h, e) in LADDERS.items():
        L = F.Ladder(bars, h, e)
        for t in "abc":
            rows, funnel = L.run(t, F.P)
            check(L, t, rows, F.P)
            write(OUT / f"entries_{NAMES[t]}_{lname}.csv", [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows])
            row = dict(pair="USDJPY", type=NAMES[t], ladder=lname, higher=h, entry=e, **count_row(rows, funnel, bars))
            row.update(buy=sum(r["side"] == "買い" for r in rows), sell=sum(r["side"] == "売り" for r in rows),
                       entry_tf_dow_agrees=sum(r["entry_tf_dow_agrees"] for r in rows),
                       ema25_supports=sum(r["ema25_supports"] for r in rows),
                       opp_by_higher_pullback_low=len({(r["side"], r["higher_pullback_low_time"]) for r in rows}),
                       distinct_targets=len({(r["side"], r["target_bar"]) for r in rows}))
            row.update(opp_by_higher_pullback_low_per_week=round(row["opp_by_higher_pullback_low"] / bars["weeks"], 2),
                       days=bars["days"], weeks=bars["weeks"])
            out.append(row)
            print(row, flush=True)
    print("days", bars["days"], "weeks", bars["weeks"])
    write(OUT / "counts.csv", out)


VARY = [("min_touch", [1, 3]), ("level_tol", [0.25, 1.0]), ("lookback", [50, 200]), ("brk", [0.0, 0.5]),
        ("zone", [0.0, 0.5]), ("depart", [0.35, 1.0]), ("wait", [24, 96]), ("bounce", [1, 6]),
        ("confirm", ["big", "prevhigh"]), ("touch_no", [1]), ("ema", [20, 50]), ("slope", [1, 10]), ("above", [3, 10]),
        ("bb_k", [0.5, 2.0]), ("walk", [3, 8]), ("bb_n", [14, 25]), ("buf", [0.0, 0.5]), ("rr", [1.0, 3.0]),
        ("target", ["entry", "all"]), ("clean", [20, 50]), ("stop_b", ["dow"])]
ONLY = dict(clean="a", min_touch="a", level_tol="a", lookback="a", depart="a", wait="a", touch_no="a", zone="ab", bounce="ab",
            confirm="ab", ema="b", above="b", stop_b="b", slope="bc", bb_k="c", walk="c", bb_n="c")


def vary():
    bars = data.build("USDJPY", ["M5", "M15", "H1", "H4"])
    out = []
    for lname, (h, e) in LADDERS.items():
        L = F.Ladder(bars, h, e)
        base = {t: L.run(t, F.P) for t in "abc"}
        for key, values in VARY:
            for v in values:
                for t in ONLY.get(key, "abc"):
                    p = dict(F.P, **{key: v})
                    rows, funnel = L.run(t, p)
                    out.append(dict(type=NAMES[t], ladder=lname, changed=key, base_value=F.P[key], value=v,
                                    base_entries=len(base[t][0]), **count_row(rows, funnel, bars)))
                print(lname, key, v, flush=True)
                write(OUT / "vary.csv", out)
    del L
    # 足の組を変えた時
    bars = data.build("USDJPY", ["M1", "M5", "M15", "H1", "H4", "D"])
    out = []
    for h, e in (("D", "H1"), ("H4", "H1"), ("H4", "M5"), ("H1", "M15"), ("M15", "M1")):
        L = F.Ladder(bars, h, e)
        for t in "abc":
            rows, funnel = L.run(t, F.P)
            out.append(dict(type=NAMES[t], higher=h, entry=e, **count_row(rows, funnel, bars)))
        print(h, e, flush=True)
        write(OUT / "vary_ladders.csv", out)


def pairs():
    out = []
    for pair in data.PAIRS[1:]:
        bars = data.build(pair, ["M5", "M15", "H1", "H4"])
        for lname, (h, e) in LADDERS.items():
            L = F.Ladder(bars, h, e)
            for t in "abc":
                rows, funnel = L.run(t, F.P)
                check(L, t, rows, F.P)
                out.append(dict(note="所有者に確認中(ほかの通貨を見てよいか)", pair=pair, type=NAMES[t], ladder=lname,
                                **count_row(rows, funnel, bars)))
            print(pair, lname, flush=True)
            write(OUT / "other_pairs_counts.csv", out)


if __name__ == "__main__":
    {"main": main, "vary": vary, "pairs": pairs}[sys.argv[1]]()
