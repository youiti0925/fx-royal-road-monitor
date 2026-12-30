"""実験。観測専用 / READY通知不可 / 売買未使用。
exits_tp5.one_trade5 を作り物の足で確かめる(本物の値動きは読まない)。  python -B test_exits_tp5.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                            # noqa: E402
import pandas as pd                                           # noqa: E402
from exits import one_trade                                   # noqa: E402
from exits_tp5 import one_trade5                              # noqa: E402

SP = .01
# 1 分足の線は固定:200SMA 99.00 / -2σ 99.80 / -1σ 99.90 / +1σ 100.10 / +2σ 100.20
M1 = dict(sma200=99.0, l2=99.8, l1=99.9, u1=100.1, u2=100.2)
M5 = dict(l2=99.5, l1=99.7, u1=100.3, u2=100.5)
FLAT = (100.0, 100.03, 99.97, 100.0)
START = pd.Timestamp("2022-09-05 00:04")                      # 合図の足 00:04、入る足 00:05


def make(after, m5_rows=None, gap_after=None, n_tail=15):
    """after = 入った足からの bid の (o,h,l,c)。m5_rows = 00:05 より後に閉じる 5 分足の {番号: dict}(番号 0 = 00:10 に閉じる)。"""
    bars = [FLAT] + list(after) + [FLAT] * n_tail
    t = pd.date_range(START, periods=len(bars), freq="min")
    if gap_after:
        step, mins = gap_after
        t = pd.DatetimeIndex([v + pd.Timedelta(minutes=mins) if i > step else v for i, v in enumerate(t)])
    d = pd.DataFrame(bars, columns=list("ohlc"))
    for n in "ohlc":
        d["a" + n] = d[n] + SP
    d.insert(0, "t", t)
    ends = pd.date_range("2022-09-05 00:05", periods=8, freq="5min")     # 最初の行は入る時に使う値
    m5 = pd.DataFrame([dict(end=v, c=100.0, ac=100.0 + SP, **M5) for v in ends])
    for j, row in (m5_rows or {}).items():
        for key, val in row.items():
            m5.loc[j + 1, key] = val
            if key == "c":
                m5.loc[j + 1, "ac"] = val + SP
    return d, {k: np.full(len(d), v) for k, v in M1.items()}, m5


def mirror(d, x, m5):
    """bid と ask を 100 で折り返して、売りの同じ形にする。"""
    m = pd.DataFrame(dict(t=d.t))
    for a, b in (("o", "o"), ("h", "l"), ("l", "h"), ("c", "c")):
        m["a" + a] = 200 - d[b]
        m[a] = m["a" + a] - SP
    y = dict(sma200=200 - x["sma200"], u2=200 - x["l2"], u1=200 - x["l1"], l1=200 - x["u1"], l2=200 - x["u2"])
    n = pd.DataFrame(dict(end=m5.end, c=200 - m5.c - SP, ac=200 - m5.c, u2=200 - m5.l2, u1=200 - m5.l1,
                          l1=200 - m5.u1, l2=200 - m5.u2))
    return m, y, n


results = []


def check(name, got, want):
    ok = all(abs(got[k] - v) < 1e-6 if isinstance(v, float) else got[k] == v for k, v in want.items())
    results.append(ok)
    if not ok:
        print("FAIL", name, {k: got[k] for k in want}, "want", want)


def both(name, made, reason, i, price, escapes=("m1", "m5")):
    """price = 買いの出る値段(None = 見送り)。売りは 200-price。"""
    d, x, m5 = made
    for esc in escapes:
        for side, args in (("buy", (d, x, m5)), ("sell", mirror(d, x, m5))):
            want = dict(reason=reason, exit_i=i)
            if price is not None:
                p = price if side == "buy" else 200 - price
                entry = args[0].ao.iat[1] if side == "buy" else args[0].o.iat[1]
                raw = (p - entry) / .01 * (1 if side == "buy" else -1)
                want.update(price=float(p), pips_no_extra=float(raw), pips_cost=float(raw - .5))
            check(f"{name} {side} {esc}", one_trade5(*args, 0, side, esc), want)


up = lambda a, b: (a, b, a - .02, b - .01)
both("stop", make([FLAT, (100, 100.02, 99.75, 99.9)]), "S12", 2, 99.8)
both("stop_gap", make([FLAT, (99.7, 99.75, 99.65, 99.7)]), "S12_gap", 2, 99.7)
both("target5", make([FLAT, (100, 100.55, 99.99, 100.0)]), "TP5", 2, 100.5)
both("m1_band_is_not_target", make([FLAT, (100, 100.45, 99.99, 100.0), FLAT, (100, 100.5, 99.99, 100.0)]), "TP5", 4, 100.5)
both("target5_gap", make([FLAT, (100.6, 100.62, 100.55, 100.6)]), "TP5_gap", 2, 100.6)
both("same_bar_tie", make([FLAT, (100, 100.6, 99.7, 100)]), "S12", 2, 99.8)
both("emergency", make([FLAT, (98.9, 98.95, 98.85, 98.9)]), "S13", 2, 98.9)
both("weekend", make([FLAT, (100, 100.05, 99.95, 100.04)], gap_after=(2, 2880)), "weekend_gap", 2, 100.04)
both("skip_past_m5", make([(100.5, 100.52, 100.45, 100.5)]), "skipped_past_target", None, None)
both("past_m1_target_only_is_entered", make([(100.3, 100.55, 100.25, 100.3)]), "TP5", 1, 100.5)
# 5 分足の線は閉じた足の値:00:10 に閉じる足の +2σ(100.15)は、00:10 に始まる足(番号 6)から使う
new_line = make([FLAT] + [up(100.0, 100.18)] * 4 + [(100.0, 100.18, 99.98, 100.0)], {0: dict(u2=100.15)})
both("previous_closed_m5", new_line, "TP5", 6, 100.15, escapes=("m5",))
# 逃げ (a):1 分足の +1σ。(b) は同じ足では逃げない
a_shape = [(100, 100.15, 99.98, 100.12), (100.12, 100.18, 100.1, 100.15), (100.15, 100.16, 100.02, 100.05), (100.06, 100.08, 100.0, 100.02)]
both("escape_m1", make(a_shape), "S11", 4, 100.06, escapes=("m1",))
d, x, m5 = make(a_shape + [(100, 100.55, 99.99, 100.0)])
both("m5_escape_ignores_m1", (d, x, m5), "TP5", 5, 100.5, escapes=("m5",))
# 逃げ (b):00:10 に閉じる足が +1σ の上、00:15 に閉じる足が下 → 00:15 の足(番号 11)の始値
b_rows = {0: dict(c=100.35), 1: dict(c=100.2)}
both("escape_m5", make([FLAT] * 10 + [(100.07, 100.08, 100.0, 100.02)], b_rows), "S11_m5", 11, 100.07, escapes=("m5",))
both("escape_m5_not_armed", make([FLAT] * 10 + [(100, 100.55, 99.99, 100.0)], {1: dict(c=100.2)}), "TP5", 11, 100.5, escapes=("m5",))
# 5 分足の +2σ を 1 分足の +2σ と同じにすると、(a) は exits.py と同じ出方になる
for name, after in (("parity_stop", [FLAT, (100, 100.02, 99.75, 99.9)]), ("parity_target", [FLAT, (100, 100.25, 99.99, 100.15)]),
                    ("parity_escape", a_shape)):
    d, x, m5 = make(after)
    m5["u2"] = 100.2
    old, new = one_trade(d, x, 0, "buy"), one_trade5(d, x, m5, 0, "buy", "m1")
    check(name, new, dict(exit_i=old["exit_i"], price=old["price"], pips_cost=old["pips_cost"]))

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
