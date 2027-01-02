"""実験。観測専用 / READY通知不可 / 売買未使用。第 11 回を作り物の値段で確かめる。python -B test_r11.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r11                                                                   # noqa: E402
from signals import np, pd                                                   # noqa: E402

results = []


def check(name, got, want):
    results.append(got == want)
    print("ok " if got == want else "NG ", name, got)


def minutes(c):
    t = pd.date_range("2022-09-05", periods=len(c), freq="1min")
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(t=t, o=o, h=np.maximum(o, c) + .002, l=np.minimum(o, c) - .002, c=c, ao=o + .003))


rng = np.random.RandomState(3)
drift = np.repeat(rng.choice([-.004, 0, .004], 24 * 25 // 8 + 1), 8 * 60)[:60 * 24 * 25]   # 8 時間ごとに向きを変える
c = 140 + np.cumsum(rng.normal(0, .02, 60 * 24 * 25) + drift)
m1 = minutes(c)
prep = r11.prepare(m1)
b, h, x, y, j, jc, v, sq = prep
# 見える線 = 前の時間までの 20 本の終値 + 今の 5 分足の終値
k = 3000
w = np.r_[h.c.values[j[k] - 19:j[k] + 1], b.c.values[k]]
check("見える線", bool(np.isclose(v["sma"][k], w.mean()) and np.isclose(v["l2"][k], w.mean() - 2 * w.std())), True)
check("作りかけの足は入れない", bool(h.t.iat[j[k]] + r11.H <= b.t.iat[k].floor("60min")), True)
check("環境の足は閉じている", bool(np.all((h.t.values[jc[300:]] + np.timedelta64(60, "m")) <= (b.t.values[300:] + np.timedelta64(5, "m")))), True)
# 作り物では場所がほとんど出ないので、次の 2 つは実際の値段(2022-08-01〜10-31)で確かめる
real = r11.load()
m1 = real[real.t < pd.Timestamp("2022-11-01")].reset_index(drop=True)
prep = r11.prepare(m1)
# 後の足を足しても、前の合図と答えが同じ
full = r11.places(prep)
cutm = int((m1.t < pd.Timestamp("2022-10-05")).sum())
part = r11.places(r11.prepare(m1.iloc[:cutm]))
keys = ["tactic", "side", "start_utc", "signal_utc", "c1", "c2", "c3", "enter", "entry", "stop", "target_far"]
limit = m1.t.iat[cutm - 1] - pd.Timedelta(minutes=10)
a, z = full[full.signal_utc < limit][keys].reset_index(drop=True), part[part.signal_utc < limit][keys].reset_index(drop=True)
check("合図がある(空の試験でない)", len(a) > 0, True)
check("後を足しても同じ", a.equals(z), True)
# 上下を反転すると買いと売りが入れ替わる
m = m1.copy()
for col in ("o", "h", "l", "c"):
    m[col] = 300 - m1[{"h": "l", "l": "h"}.get(col, col)]
m["ao"] = m.o + .003
mir = r11.places(r11.prepare(m))
flip = {"buy": "sell", "sell": "buy"}
key = lambda t, f: sorted((r.tactic, f.get(r.side, r.side), str(r.start_utc), str(r.signal_utc), r.status) for r in t.itertuples())   # noqa: E731
check("売りは買いの逆", key(full, flip) == key(mir, {}), True)
# 期限は 60 分足の本数(戦術① 21 本)。合図を出さない足で数える
n = 600
lo, c_, m_, sd = np.full(n, 10.0), np.full(n, 10.0), np.full(n, 10.0), np.ones(n)
lo[100] = 7.0
none = np.zeros(n, bool)
hour = np.arange(n) // 12 + 60
got = r11.detect(lo, c_, m_, sd, m_ - 2, m_ - 3, none, none, none, hour, hour - 1, np.ones(n, bool), np.zeros(200, bool))
check("期限切れは 60 分足 22 本目", [(p["tactic"], p["status"], int(hour[p["end_i"]] - hour[p["low_i"]])) for p in got], [("T1", "期限切れ", 22)])
# 戦術②の順番:-3σ → 反発 → もう一度 -2σ(安値切り上げ)→ 合図
blue, fl = none.copy(), none.copy()
lo[:] = c_[:] = 10.0
lo[100], c_[100] = 7.0, 7.5
c_[101], lo[101], blue[101] = 9.0, 8.5, True
lo[102] = 8.1
fl[103] = True
trend = np.ones(200, bool)
got = r11.detect(lo, c_, m_, sd, m_ - 2, m_ - 3, blue, fl, none, hour, hour - 1, np.zeros(n, bool), trend)
check("戦術②の順番", [(p["tactic"], p["dip_i"], p["bounce_i"], p["low_i"], p["k"]) for p in got], [("T2", 100, 101, 102, 103)])
print(sum(results), "/", len(results))
