"""実験。観測専用 / READY通知不可 / 売買未使用。
exits.one_trade を作り物の足で確かめる。  python -B test_exits.py 作業フォルダ(リポジトリの外)"""
import sys
import tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                            # noqa: E402
import pandas as pd                                           # noqa: E402
from exits import one_trade                                   # noqa: E402

WORK = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
assert Path(__file__).resolve().parents[3] not in WORK.resolve().parents
WORK.mkdir(parents=True, exist_ok=True)
SP = .01                                                      # ask = bid + 1 pip
# 線は固定:200SMA 99.00 / -2σ 99.80 / -1σ 99.90 / +1σ 100.10 / +2σ 100.20(買い)
BANDS = dict(sma200=99.0, l2=99.8, l1=99.9, u1=100.1, u2=100.2)
FLAT = (100.0, 100.03, 99.97, 100.0)


def make(name, after, gap_after=None, bands=None, n_tail=2, tail=True):
    """after = 入った足からの bid の (o,h,l,c)。足 0 = 合図の足。"""
    bars = [FLAT] + list(after) + ([FLAT] * n_tail if tail else [])
    t = pd.date_range("2022-09-05 00:00", periods=len(bars), freq="min")
    if gap_after is not None:
        step, mins = gap_after
        t = pd.DatetimeIndex([v + pd.Timedelta(minutes=mins) if i > step else v for i, v in enumerate(t)])
    d = pd.DataFrame(bars, columns=list("ohlc"))
    for n in "ohlc":
        d["a" + n] = d[n] + SP
    d.insert(0, "t", t)
    d.to_csv(WORK / f"{name}.csv", index=False)
    d = pd.read_csv(WORK / f"{name}.csv", parse_dates=["t"])
    x = {k: np.full(len(d), v) for k, v in dict(BANDS, **(bands or {})).items()}
    return d, x


def mirror(d, x):
    """bid と ask を 100 で折り返して、売りの同じ形にする。"""
    m = pd.DataFrame(dict(t=d.t))
    for a, b in (("o", "o"), ("h", "l"), ("l", "h"), ("c", "c")):
        m["a" + a] = 200 - d[b]                                # 売りの出は ask
        m[a] = m["a" + a] - SP
    y = dict(sma200=200 - x["sma200"], u2=200 - x["l2"], u1=200 - x["l1"], l1=200 - x["u1"], l2=200 - x["u2"])
    return m, y


# 名前, 足(入った足から), 理由, 出る足, 値段(買い), 追加の引数
CASES = [
    ("stop", [FLAT, (100, 100.02, 99.75, 99.9)], "S12", 2, 99.8, {}),
    ("stop_exact_touch", [(100, 100.02, 99.8, 99.9)], "S12", 1, 99.8, {}),
    ("stop_gap", [FLAT, (99.7, 99.75, 99.65, 99.7)], "S12_gap", 2, 99.7, {}),
    ("stop_gap_on_entry_bar", [(99.78, 99.9, 99.7, 99.85)], "S12_gap", 1, 99.78, {}),
    ("target1", [FLAT, (100, 100.25, 99.99, 100.15)], "S10", 2, 100.2, {}),
    ("target1_gap", [FLAT, (100.3, 100.35, 100.28, 100.3)], "S10_gap", 2, 100.3, {}),
    ("same_bar_tie", [FLAT, (100, 100.3, 99.7, 100)], "S12", 2, 99.8, {}),
    ("target2", [(100, 100.15, 99.98, 100.12), (100.12, 100.18, 100.1, 100.15), (100.15, 100.16, 100.02, 100.05),
                 (100.06, 100.08, 100.0, 100.02)], "S11", 4, 100.06, {}),
    ("target2_not_armed", [(100, 100.09, 99.95, 100.05), (100.05, 100.06, 99.9, 99.92), (99.92, 100.25, 99.9, 100.2)], "S10", 3, 100.2, {}),
    ("target2_stop_first_in_next_bar", [(100, 100.15, 99.98, 100.12), (100.12, 100.13, 100.0, 100.05), (100.04, 100.05, 99.7, 99.75)],
     "S11", 3, 100.04, {}),
    ("emergency", [FLAT, (98.9, 98.95, 98.85, 98.9)], "S13", 2, 98.9, {}),
    ("gap_below_low_but_above_sma200", [FLAT, (99.9, 100.25, 99.88, 100.0)], "S10", 2, 100.2, {}),
    ("below_sma200_without_gap", [FLAT, (99.98, 100.0, 98.9, 98.95)], "S12", 2, 99.8, {}),
    ("weekend", [FLAT, (100, 100.05, 99.95, 100.04), FLAT], "weekend_gap", 2, 100.04, dict(gap_after=(2, 2880))),
    ("gap_59min_is_not_cut", [FLAT, (100, 100.05, 99.95, 100.04), (100, 100.25, 99.99, 100.2)], "S10", 3, 100.2, dict(gap_after=(2, 58))),
    ("gap_60min_is_cut", [FLAT, (100, 100.05, 99.95, 100.04), FLAT], "weekend_gap", 2, 100.04, dict(gap_after=(2, 59))),
    ("touch_on_last_bar_before_weekend", [FLAT, (100, 100.25, 99.99, 100.1)], "S10", 2, 100.2, dict(gap_after=(2, 2880))),
    ("data_end", [FLAT, (100, 100.05, 99.95, 100.03)], "data_end", 2, 100.03, dict(tail=False)),
]

results = []


def check(name, got, want):
    ok = all(abs(got[k] - v) < 1e-6 if isinstance(v, float) else got[k] == v for k, v in want.items())
    results.append(ok)
    if not ok:
        print("FAIL", name, {k: got[k] for k in want}, "want", want)


for name, after, reason, i, price, kw in CASES:
    d, x = make(name, after, **kw)
    entry = d.ao.iat[1]
    raw = (price - entry) / .01
    check(name + " buy", one_trade(d, x, 0, "buy"),
          dict(reason=reason, exit_i=i, price=float(price), pips_no_extra=float(raw), pips_cost=float(raw - .5)))
    m, y = mirror(d, x)
    # 売りは bid で入り ask で出る
    s_entry = m.o.iat[1]
    s_price = 200 - price
    s_raw = (s_entry - s_price) / .01
    check(name + " sell", one_trade(m, y, 0, "sell"),
          dict(reason=reason, exit_i=i, price=float(s_price), pips_no_extra=float(s_raw), pips_cost=float(s_raw - .5)))

# 線は 1 本前の値(A08):その足の線なら触れるが、1 本前の線では触れない
d, x = make("previous_bar_line", [FLAT, (100, 100.15, 99.95, 100), (100, 100.15, 99.95, 100)])
x["u2"][2] = 100.12
check("previous_bar_line", one_trade(d, x, 0, "buy"), dict(reason="S10", exit_i=3, price=100.12))
# 見送り:ask の始値が合図の足の +2σ にちょうど届く / 越える。届かなければ入る
for name, op, skip in (("skip_at", 100.19, True), ("skip_through", 100.3, True), ("no_skip", 100.185, False)):
    d, x = make(name, [(op, 100.25, op - .02, op)])      # 始値は利確の線の手前、足の中で届く
    r = one_trade(d, x, 0, "buy")
    check(name + " buy", r, dict(reason="skipped_past_target" if skip else "S10", exit_i=None if skip else 1))
    m, y = mirror(d, x)
    # 売りは bid の始値 = 200 - ask の始値(買い)で同じ境目
    check(name + " sell", one_trade(m, y, 0, "sell"), dict(reason="skipped_past_target" if skip else "S10"))

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
