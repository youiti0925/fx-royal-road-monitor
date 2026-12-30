"""実験。観測専用 / READY通知不可 / 売買未使用。作り物の足で signals_confirm を確かめる。  python -B test_signals_confirm.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                             # noqa: E402
import pandas as pd                                            # noqa: E402
from signals_confirm import confirm                            # noqa: E402

# 線は固定:200SMA 99 / -2σ 99.8 / -1σ 99.9 / 20SMA 100 / +2σ 100.2
LINES = dict(sma200=99.0, l2=99.8, l1=99.9, sma20=100.0, u1=100.1, u2=100.2)
WAITING = (99.95, 99.97, 99.93, 99.95)


def make(after, sma200=99.0):
    #     0: 20SMA の上(押しの前) / 1: 下抜け / 2: 下 / 3: 戻り高値 99.99 / 4,5: 下 / 6: 準備(k)
    head = [(100.0, 100.12, 99.99, 100.05), (99.98, 99.99, 99.85, 99.87), (99.87, 99.92, 99.82, 99.88),
            (99.88, 99.99, 99.87, 99.92), (99.92, 99.93, 99.86, 99.89), (99.89, 99.9, 99.83, 99.85), (99.85, 99.94, 99.84, 99.93)]
    bars = head + after + [WAITING] * 25
    d = pd.DataFrame(bars, columns=list("ohlc"))
    d["ao"], d["ah"] = d.o + .01, d.h + .01
    d.insert(0, "t", pd.date_range("2022-09-05", periods=len(d), freq="min"))
    x = {k: np.full(len(d), v) for k, v in LINES.items()}
    x["sma200"][:] = sma200
    return d, x


def mirror(d, x):
    m = pd.DataFrame(dict(t=d.t, o=200 - d.o, h=200 - d.l, l=200 - d.h, c=200 - d.c))
    m["ao"], m["ah"] = m.o + .01, m.h + .01
    y = dict(sma200=200 - x["sma200"], sma20=200 - x["sma20"], u1=200 - x["l1"], l1=200 - x["u1"], u2=200 - x["l2"], l2=200 - x["u2"])
    return m, y


results = []


def both(name, made, how, **want):
    d, x = made
    for side, (a, b) in (("buy", (d, x)), ("sell", mirror(d, x))):
        got = confirm(a, b, 6, 1, side, how)
        w = dict(want)
        if "level" in w and side == "sell":
            w["level"] = 200 - w["level"]
        ok = all(abs(got[k] - v) < 1e-6 if isinstance(v, float) else got[k] == v for k, v in w.items())
        results.append(ok)
        if not ok:
            print("FAIL", name, side, {k: got.get(k) for k in w}, "want", w)


up = [WAITING, (99.95, 99.98, 99.94, 99.97), (99.97, 100.03, 99.96, 100.02)]   # 8 本目で 99.99 越え・9 本目で 20SMA 越え
both("H_breaks_pivot", make([WAITING, (99.95, 99.999, 99.94, 99.995)]), "H", status="entered", j=8, level=99.99, pivot=True)
both("M_needs_sma20", make(up), "M", status="entered", j=9, wait=3)
both("H_on_same_path", make(up), "H", status="entered", j=9)
both("M_bear_candle_no", make([(100.05, 100.06, 100.0, 100.02)]), "M", status="expired", j=26)
both("cancel_below", make([(99.95, 99.96, 99.85, 99.88)] + up), "M", status="cancel_below", j=7)
both("sma200_rule_waits", make(up, sma200=99.85), "M", status="expired")
both("past_target", make([(100.0, 100.25, 99.99, 100.22), (100.22, 100.3, 100.2, 100.25)]), "M", status="skipped_past_target", j=7)
both("now", make([]), "now", status="entered", j=6, wait=0, touched="×")
both("touched", make([(99.95, 100.03, 99.79, 100.02)]), "M", status="entered", j=7, touched="○")
print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
