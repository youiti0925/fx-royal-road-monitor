"""手順KC の試し。本物の勝ち負けは読まない。
  python3 -B step_kc_test.py break      本物の値段(前の年)で、時刻より後の足を壊しても波形が変わらないか(60 時刻)
  python3 -B step_kc_test.py hand       手で答えを出した 6 例
  python3 -B step_kc_test.py walk 始め 回   でたらめの値動き(間違い合格)
  python3 -B step_kc_test.py weak 始め 回   弱い手がかりを入れた値動き
  python3 -B step_kc_test.py sum        walk・weak の結果をまとめる
walk・weak は軽い設定:60 分おき・間隔 2 つ・境目 1 個(672 型)・C 3 つ・値段の差(売値と買値)0。"""
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import step_kc_wave as K
import numpy as np

LIGHT = K.CFG | dict(step=60, dil=(1, 4), nbias=1, Cs=(3e-5, 3e-4, 3e-3))


def brk():
    m1 = K.read_m1(K.SPLIT); bk = K.Book(m1); rs = np.random.RandomState(41)
    T = K.grid(bk, K.START, K.SPLIT, K.CFG); T = T[bk.waves(T)[0]]; bad = 0
    for T0 in rs.choice(T, 60, replace=False):
        a = int(np.searchsorted(bk.t, T0 - 40 * K.DAY)); b = int(np.searchsorted(bk.t, T0))
        q = {k: v[a:b + 3000].copy() for k, v in m1.items()}
        for k in K.PX: q[k][b - a:] = 50 + 100 * rs.rand(len(q[k]) - (b - a))
        x, y = K.Book(q).waves([T0]), bk.waves([T0])
        bad += not (x[0][0] == y[0][0] and all(np.array_equal(u, v) for u, v in zip(x[1], y[1])) and x[2][0] == y[2][0] and x[3][0] == y[3][0])
    print("後の足を壊した 60 時刻、違う時刻", bad)


def flat(n, t0=0, price=100.0):
    m = {"t": np.arange(t0, t0 + n)}
    for k in K.PX: m[k] = np.full(n, price)
    return m


def hand():
    res = []
    m = flat(100); m["BidHigh"][12] = 101.0; y, at = K.labels(K.Book(m), [10], [1.0], 10 ** 9); res.append(("上が先", y[0] == 1 and at[0] == 12))
    m = flat(100); m["BidLow"][15] = 99.0; m["BidHigh"][20] = 101.0; y, at = K.labels(K.Book(m), [10], [1.0], 10 ** 9); res.append(("下が先", y[0] == 0 and at[0] == 15))
    m = flat(100); m["BidLow"][15] = 99.0; m["BidHigh"][15] = 101.0; y, _ = K.labels(K.Book(m), [10], [1.0], 10 ** 9); res.append(("同じ足で両方は除く", np.isnan(y[0])))
    m = flat(100); m["t"][30:] += 2880; m["BidHigh"][40] = 101.0; y, _ = K.labels(K.Book(m), [10], [1.0], 10 ** 9)
    y2, _ = K.labels(K.Book(flat(100) | {"BidHigh": np.where(np.arange(100) == 40, 101.0, 100.0)}), [10], [1.0], 40); res.append(("途切れ・期限の後は除く", np.isnan(y[0]) and np.isnan(y2[0])))
    # 波形:1 分ごとに +0.01 の坂、高値 = 安値 = 終値。5 分足の真の値幅 = 0.05 → ATR20 = 0.05
    m = flat(6000); p = 100 + 0.01 * np.arange(6000)
    for k in K.PX: m[k] = p.copy()
    ok, W, a5, a15 = K.Book(m).waves([5400])
    v = (bool(ok[0]) and abs(a5[0] - .05) < 1e-9 and abs(a15[0] - .15) < 1e-9 and abs(W[0][0][-1]) < 1e-6 and abs(W[0][0][-2] - (-.01) / (.05 * np.sqrt(.2))) < 1e-4
         and abs(W[1][0][-2] - (-.05) / .05) < 1e-4 and abs(W[3][0][-1] - 0) < 1e-6)
    res.append(("坂の波形と ATR", bool(v)))
    rng = np.random.default_rng(1); X = [rng.normal(size=(50, n)).astype(np.float32) for _, n in K.SERIES]; B = K.make_bias(X, K.CFG)
    D, E = K.features(X, B, K.CFG), K.features([-x for x in X], B, K.CFG); w = rng.normal(size=D.shape[1])
    res.append(("裏返すと確率が 1−p", np.abs(K.proba(D, w) + K.proba(E, w) - 1).max() < 1e-5 and D.shape[1] == 2688))
    for name, good in res: print(name, "○" if good else "×")
    print("合った", sum(bool(g) for _, g in res), "/", len(res))


def world(seed, drift):
    """でたらめの値動き 2 年(平日だけ)。drift > 0 は、直前 60 分の向きへ少し流れる(240 分ごとに効き目の符号は同じ)。"""
    rng = np.random.default_rng(seed)
    days = np.arange(K.HIST // K.DAY, K.END // K.DAY); days = days[(days + 3) % 7 < 5]
    t = (days[:, None] * K.DAY + np.arange(K.DAY)[None, :]).ravel(); n = len(t); s = 0.02
    e = rng.normal(0, s, n)
    if drift:
        r = np.empty(n); cs = np.zeros(n + 1)
        for i in range(0, n, 60):                           # 60 分のかたまりごと:前の 60 分の向きへ流す
            d = drift * s * np.sign(cs[i] - cs[max(i - 60, 0)]); j = min(i + 60, n)
            r[i:j] = e[i:j] + d; cs[i + 1:j + 1] = cs[i] + np.cumsum(r[i:j])
        e = r
    c = 120 + np.cumsum(e); o = np.r_[120, c[:-1]]
    wig = np.abs(rng.normal(0, s / 2, (2, n)))
    h, l = np.maximum(o, c) + wig[0], np.minimum(o, c) - wig[1]
    return dict(t=t, BidOpen=o, BidHigh=h, BidLow=l, BidClose=c, AskOpen=o, AskHigh=h, AskLow=l), rng


def scenes(book, rng, a, b, n):
    T = K.grid(book, a, b, K.CFG); T = np.sort(rng.choice(T, n, replace=False)); sg = rng.choice([-1, 1], n)
    return T, sg


def scene_R(book, T, sg, a15):
    """場面の損得:損切り 1 つ分・利確 2 つ分(c2_trades を 1 回ずつ)。"""
    R = np.full(len(T), np.nan)
    for i in range(len(T)):
        tr, _ = K.c2_trades(book, T[i:i + 1], np.array([1.0 if sg[i] > 0 else 0.0]), a15[i:i + 1], 0.5)
        if len(tr): R[i] = tr.R.iat[0]
    return R


def one(seed, drift):
    m1, rng = world(seed, drift); full = K.Book(m1); cut = int(np.searchsorted(m1["t"], K.SPLIT))
    past = K.Book({k: v[:cut] for k, v in m1.items()})
    T0, s0 = scenes(past, rng, K.START, K.SPLIT, 900); T1, s1 = scenes(full, rng, K.SPLIT, K.END - 20 * K.DAY, 750)
    info, B, w, _oof, _pm, _side = K.learn(past, T0, s0, LIGHT)
    ok, W, _, a15 = full.waves(T1); p = K.proba(K.features(W, B, LIGHT), w); side = np.where(ok, np.where(s1 > 0, p, 1 - p), np.nan)
    r1 = K.judge_c1(T1, side, scene_R(full, T1, s1, a15), info["C1の境目"], 2000)
    G = K.grid(full, K.SPLIT, K.END, LIGHT); ok, W, _, a15 = full.waves(G); G, a15, W = G[ok], a15[ok], [v[ok] for v in W]
    tr, _ = K.c2_trades(full, G, K.proba(K.features(W, B, LIGHT), w), a15, info["C2の境目"])
    r2 = K.judge_c2(tr["t_分"].to_numpy(), tr.R.to_numpy(float), 4000)
    y, _ = K.labels(full, G, a15, K.END); q = K.proba(K.features(W, B, LIGHT), w); k = ~np.isnan(y)
    return dict(seed=seed, drift=drift, 前の年の差=info["差"], 後の年の差=float(np.log(2) - K.logloss(y[k], q[k])), 当たり=float(((q[k] > .5) == y[k]).mean()),
                p1=r1["片側の割合"], 差1=r1.get("差"), p2=r2["片側の割合"], 平均2=r2.get("平均"), 回2=r2["回"])


def run(kind, start, n):
    with open(K.WORK / f"{kind}_{start}.jsonl", "w") as h:
        for i in range(start, start + n):
            h.write(json.dumps(one(1000 + i if kind == "walk" else 5000 + i, 0.0 if kind == "walk" else DRIFT), ensure_ascii=False) + "\n"); h.flush()


DRIFT = 0.02


def summary():
    import glob
    for kind in ("walk", "weak"):
        d = [json.loads(l) for f in glob.glob(str(K.WORK / f"{kind}_*.jsonl")) for l in open(f)]
        if not d: continue
        c1 = sum(x["p1"] is not None and x["p1"] <= .05 and x["差1"] > 0 for x in d)
        c2 = sum(x["p2"] is not None and x["p2"] <= .05 and x["平均2"] > 0 for x in d)
        print(kind, "回数", len(d), "C1 合格", c1, "C2 合格", c2, "後の年の当たり平均", round(float(np.mean([x["当たり"] for x in d])), 4),
              "log loss の差 > 0 の回(前の年・後の年)", sum(x["前の年の差"] > 1e-4 for x in d), sum(x["後の年の差"] > 1e-4 for x in d))


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "break": brk()
    elif a == "hand": hand()
    elif a == "sum": summary()
    else: run(a, int(sys.argv[2]), int(sys.argv[3]))
