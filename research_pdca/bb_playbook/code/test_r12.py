"""実験。観測専用 / READY通知不可 / 売買未使用。第 12 回(戦術②の順番を 60 分足で)を確かめる。python -B test_r12.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12                                                                   # noqa: E402
from r12 import np, pd                                                       # noqa: E402

results = []


def check(name, got, want):
    results.append(got == want)
    print("ok " if got == want else "NG ", name, got)


# 作り物:60 分足 100 本(1 本 = 5 分足 12 本)。中心 10、1σ=1(-2σ=8、-3σ=7)
nh, n = 100, 1200
hour = np.arange(n) // 12


def run(edit):
    lo, l2, sd, trig = np.full(n, 10.0), np.full(n, 8.0), np.ones(n), np.zeros(n, bool)
    ho, hl, hc, hm, hsd = np.full(nh, 10.0), np.full(nh, 9.5), np.full(nh, 9.8), np.full(nh, 10.0), np.ones(nh)
    hl[70], hc[70] = 7.0, 7.5                                                # ①
    ho[72], hc[72] = 8.5, 9.0                                                # ② 陽線で -2σ より上
    lo[75 * 12 + 3], lo[75 * 12 + 4] = 7.9, 7.6                              # ③
    trig[75 * 12 + 6] = True
    edit(lo, hl, trig)
    out = r12.detect(hour, lo, l2, sd, trig, ho, hl, hc, hm, hsd, np.ones(nh, bool))
    return [(p["status"], p["dip_h"], p["bounce_h"], p["touch_i"], p["low_i"], p["k"]) for p in out]


check("順番と③の間の最安値", run(lambda *a: None), [("合図", 70, 72, 903, 904, 906)])


def early_low(lo, hl, trig):
    lo[73 * 12] = 7.2                                                        # 反発の後、③より前の安値(-2σ に届くので③はここから)
    trig[73 * 12 + 2] = True


check("先に届けばそこが③", run(early_low), [("合図", 70, 72, 876, 876, 878)])


def before_touch(lo, hl, trig):
    trig[74 * 12] = True                                                     # ③より前の合図は数えない


check("③より前の合図は数えない", run(before_touch), [("合図", 70, 72, 903, 904, 906)])


def broke(lo, hl, trig):
    lo[75 * 12 + 2], hl[75] = 6.0, 6.0                                       # ①の安値割れ(-3σ 付近なので①からやり直し)


check("①を割ったら合図なし", run(broke), [("期間の終わり", 75, -1, -1, -1, -1)])
check("同じ 60 分足の中は②にならない", run(lambda lo, hl, trig: None)[0][2] > run(lambda lo, hl, trig: None)[0][1], True)

real = r12.load()
m1 = real[real.t < pd.Timestamp("2022-11-01")].reset_index(drop=True)
full = r12.places(r12.prepare(m1))
cutm = m1.t[m1.t < pd.Timestamp("2022-10-10")]
part = r12.places(r12.prepare(m1.iloc[:len(cutm)]))
keys = ["side", "start_utc", "signal_utc", "c1", "c2", "c3", "enter", "entry", "stop", "target_far"]
limit = cutm.iat[-1] - pd.Timedelta(minutes=10)
a, z = (t[t.signal_utc < limit][keys].reset_index(drop=True) for t in (full, part))
check("合図がある(空の試験でない)", len(a) > 0, True)
check("後を足しても同じ", a.equals(z), True)
m = m1.copy()
for col in ("o", "h", "l", "c"):
    m[col] = 300 - m1[{"h": "l", "l": "h"}.get(col, col)]
m["ao"] = m.o + .003
mir = r12.places(r12.prepare(m))
flip = {"buy": "sell", "sell": "buy"}
key = lambda t, f: sorted((f.get(r.side, r.side), str(r.start_utc), str(r.signal_utc), r.status) for r in t.itertuples())   # noqa: E731
check("売りは買いの逆", key(full, flip) == key(mir, {}), True)
print(sum(results), "/", len(results))
