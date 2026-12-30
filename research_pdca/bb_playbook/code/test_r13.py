"""実験。観測専用 / READY通知不可 / 売買未使用。第 13 回を確かめる。python -B test_r13.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12                                                                   # noqa: E402
import r13                                                                   # noqa: E402
from signals import indicators                                               # noqa: E402
from r13 import np, pd                                                       # noqa: E402

results = []


def check(name, got, want):
    results.append(got == want)
    print("ok " if got == want else "NG ", name, got)


def env_of(c):
    b = pd.DataFrame(dict(o=c, h=c, l=c, c=c))
    return r13.classify(r13.measures(indicators(b)), .3, .6, 10)


i = np.arange(150)
wave = np.where(i % 2 == 0, 100.1, 99.9)
check("横の帯は平行", env_of(wave)[-1], "parallel")
check("上げ続けは上向き", env_of(100 + .1 * i)[-1], "up")
check("下げ続けは下向き", env_of(100 - .1 * i)[-1], "down")
m = dict(c10=np.array([.7, .7, 0, .2]), u10=np.array([.5, -.1, .4, .2]), l10=np.array([-.9, .1, 0, -.2]))
check("反対側の線は見ない・同じ側は要る・片方の線が傾けば平行でない", list(r13.classify(m, .3, .6, 10)), ["up", "neither", "neither", "parallel"])
rows = r13.best({k + str(n): np.zeros(3) for n in (10, 20) for k in "cul"}, np.arange(3), ["8", "8", "8"])
check("同点は a と c が小さい方・n は 10", (rows[0][2], rows[0][3], rows[0][4]), (.1, .1, 10))

# ①→③ の上限(作り物):③が ① から 25 本後なら、上限 20 では場所が切れて合図なし、42 では合図
nh, n = 100, 1200
hour = np.arange(n) // 12


def run(limit):
    lo, l2, sd, trig = np.full(n, 10.0), np.full(n, 8.0), np.ones(n), np.zeros(n, bool)
    ho, hl, hc, hm, hsd = np.full(nh, 10.0), np.full(nh, 9.5), np.full(nh, 9.8), np.full(nh, 10.0), np.ones(nh)
    hl[70], hc[70], ho[72], hc[72] = 7.0, 7.5, 8.5, 9.0
    lo[95 * 12 + 3] = 7.9
    trig[95 * 12 + 6] = True
    return [(p["status"], p["k"]) for p in r12.detect(hour, lo, l2, sd, trig, ho, hl, hc, hm, hsd, np.ones(nh, bool), touch_limit=limit)]


check("上限 20 本", run(20), [("期限切れ", -1)])
check("上限 42 本", run(42), [("合図", 95 * 12 + 6)])

# 後の足を差し替えても同じ(実際の値段 2022-08〜11。切る所より後を別の値段にする)
real = r13.load()
m1 = real[real.t < pd.Timestamp("2022-12-01")].reset_index(drop=True)
cut = pd.Timestamp("2022-11-01")
other = m1.copy()
later = other.t >= cut
rng = np.random.RandomState(1)
walk = other.c[~later].iat[-1] + np.cumsum(rng.normal(0, .03, int(later.sum())))
other.loc[later, "o"] = walk
other.loc[later, "c"] = walk
other.loc[later, "h"] = walk + .02
other.loc[later, "l"] = walk - .02
other.loc[later, "ao"] = walk + .003


def answers(m):
    prep = r13.prepare(m)
    h, y = prep[1], prep[3]
    env = r13.classify(r13.measures(y), .3, .6, 10)
    t2 = r13.t2_places(prep, .3, .6, 10)
    keys = ["side", "start_utc", "signal_utc", "c1", "c2", "c3", "enter", "entry", "stop", "target_far"]
    before = cut - pd.Timedelta(hours=2)
    t1 = r13.t1_places(h, y, env)
    return (list(env[(h.t < before).values]), t2[t2.signal_utc < before][keys].reset_index(drop=True),
            t1[t1.h1_bar_utc < before].reset_index(drop=True))


a, z = answers(m1), answers(other)
check("空の試験でない(合図・場所がある)", (len(a[1]) > 0, len(a[2]) > 0), (True, True))
check("後を差し替えても環境が同じ", a[0] == z[0], True)
check("後を差し替えても戦術②の答えが同じ", a[1].equals(z[1]), True)
check("後を差し替えても戦術①の場所が同じ", a[2].equals(z[2]), True)
print(sum(results), "/", len(results))
