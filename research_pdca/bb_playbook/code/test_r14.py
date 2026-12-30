"""実験。観測専用 / READY通知不可 / 売買未使用。第 14 回を確かめる。python -B test_r14.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r14                                                                   # noqa: E402
from r14 import np, pd                                                       # noqa: E402

results = []


def check(name, got, want):
    results.append(got == want)
    print("ok " if got == want else "NG ", name, got)


h = pd.DataFrame(dict(h=[2.0] * 13 + [5.0, 2.0], l=[1.0] * 13 + [4.0, 1.0], c=[1.5] * 13 + [4.5, 1.5]))
a = r14.atr(h)
check("ATR=TR(前の終値との差も入れる)の14本の平均", [bool(np.isnan(a[12])), round(float(a[13]), 4), round(float(a[14]), 4)],
      [True, round((13 + 3.5) / 14, 4), round((12 + 3.5 + 3.5) / 14, 4)])
m = dict(c5=np.array([.3, .3, .3, -.3, 0]), u5=np.array([.9, .9, .1, .9, .9]), l5=np.array([-.9, .1, .1, -.9, .9]))
check("上向き・片方の線が平行でなくても上・平行が先・下向き・どれでもない", list(r14.classify(m, .7, .2, 5)), ["up", "up", "parallel", "down", "neither"])
z = r14.best({k + str(n): np.zeros(2) for n in (5, 10) for k in "cul"}, np.arange(2), ["8", "8"])
check("同点は n・a・c が小さい方", z[0][1:], (5, .1, .1))

real = r14.load()
m1 = real[real.t < pd.Timestamp("2022-12-01")].reset_index(drop=True)
cut = pd.Timestamp("2022-11-01")
other = m1.copy()
later = other.t >= cut
walk = other.c[~later].iat[-1] + np.cumsum(np.random.RandomState(1).normal(0, .03, int(later.sum())))
for col, d in (("o", 0), ("c", 0), ("h", .02), ("l", -.02), ("ao", .003)):
    other.loc[later, col] = walk + d


def answers(x):
    hh = r14.bars(x, r14.H1)
    m = r14.measures(hh, r14.indicators(hh))
    before = (hh.t < cut - pd.Timedelta(hours=1)).values
    return list(r14.classify(m, .7, .2, 5)[before]), np.nan_to_num(np.c_[m["atr"], m["c5"], m["u5"], m["l5"]][before])


p, q = answers(m1), answers(other)
check("空の試験でない", sorted(set(p[0])), ["down", "neither", "parallel", "up"])
check("後の足を差し替えても環境と数が同じ", p[0] == q[0] and bool(np.array_equal(p[1], q[1])), True)
print(sum(results), "/", len(results))
