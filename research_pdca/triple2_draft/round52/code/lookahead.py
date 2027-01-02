"""点検(52回目 E): 判断の時より後の1分足を全部でたらめな値に置き換え、それまでの入りと記録が全部同じかを見る。成績は計算しない。
 python lookahead.py small <番号...> / big <番号...>   (small は pool.csv の far の行番号 0〜、big は版1の番号 0〜)"""
import sys, os, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; OUT = HERE.parent
which = sys.argv[1]
sys.path.insert(0, str(HERE.parents[2] / f"{which}_wave/code"))
CV = "SW_CACHE" if which == "small" else "TRIPLE2_CACHE"
import numpy as np, pandas as pd


def scramble(d, T, cols, seed):
    """t >= T の行だけ、最後の本物の値から始まるでたらめな歩き(1分の幅は本物の約2倍)に置き換える。"""
    k = np.nonzero((d.t >= pd.Timestamp(T)).values)[0]; g = np.random.default_rng(seed); d = d.copy()
    last = float(d[cols["c"]].values[k[0] - 1]) if len(k) and k[0] else 130.0
    c = np.clip(last + np.cumsum(g.normal(0, .03, len(k))), 60, 260); o = np.r_[last, c[:-1]][:len(k)]
    v = dict(o=o, c=c, h=np.maximum(o, c) + abs(g.normal(0, .02, len(k))), l=np.minimum(o, c) - abs(g.normal(0, .02, len(k))))
    for key, name in cols.items():
        a = d[name].values.astype(float).copy(); a[k] = v[key]; d[name] = a
    return d, len(k)


norm = lambda r: repr({k: (float(v) if isinstance(v, (int, float, np.number)) and not isinstance(v, (bool, np.bool_)) else str(v)) for k, v in sorted(r.items())})
res = []
if which == "small":
    import data, rules, run
    read0 = data._read
    pool = pd.read_csv(HERE.parents[2] / "small_wave/data/pool.csv", encoding="utf-8-sig"); pool = pool[pool.target == "far"].reset_index(drop=True)

    def table(name):
        bars = data.load_bars(); ctx, pairs = rules.Ctx(bars), {}
        got, _ = run.evaluate(bars, ctx, name, pairs); sp = data.spread_table()
        return [r for k in got for r in run.record(bars, ctx, name, got[k], pairs, sp).to_dict("records")]
    for i in map(int, sys.argv[2:]):
        row = pool.iloc[i]; T = row.time
        base = table(row.ladder); n = [0]

        def fake(columns):
            d = read0(columns)
            m = dict(o="BidOpen", h="BidHigh", l="BidLow", c="BidClose") if "BidOpen" in columns else dict(c="BidClose")
            d, n[0] = scramble(d, T, m, 52 + i)
            if "AskClose" in columns:
                d.loc[d.t >= pd.Timestamp(T), "AskClose"] = 999.0
            return d
        old = os.environ[CV]; data._read = fake; os.environ[CV] = tempfile.mkdtemp(prefix="chk52_")
        got = table(row.ladder); data._read = read0; os.environ[CV] = old
        a, b = ([norm(r) for r in x if r["time"] <= T] for x in (base, got))
        later = [norm(r) for r in base if r["time"] > T] == [norm(r) for r in got if r["time"] > T]
        res.append(dict(study="small", no=i, ladder=row.ladder, side=row.side, decision=T, replaced_minutes=n[0], entries_until=len(a), same=a == b, entry_there=any(r["time"] == T and r["side"] == row.side for r in got), later_entries_differ=not later))
        print(res[-1], flush=True)
else:
    import common, finder, rules as Q
    read0 = common.read_m1
    J = Q.load(); full = J.choose(False); rows = list(full.itertuples())
    pack = lambda j, d, T: [norm(dict(r._asdict(), Index=0)) + norm({k: v for k, v in j.record(r).items()}) for r in d.itertuples() if r.time <= T]
    for i in map(int, sys.argv[2:]):
        T = rows[i].time; n = [0]

        def fake(year, P):
            d, k = scramble(read0(year, P), T, dict(o="o", h="h", l="l", c="c"), 52 + i + year); n[0] += k
            return d
        old = os.environ[CV]; common.read_m1 = fake; os.environ[CV] = tempfile.mkdtemp(prefix="chk52_")
        K = Q.load(); d = K.choose(False); common.read_m1 = read0; os.environ[CV] = old
        a, b = pack(J, full, T), pack(K, d, T)
        res.append(dict(study="big", no=i + 1, ladder="H4>M5", side=rows[i].side, decision=T, replaced_minutes=n[0], entries_until=len(a), same=a == b, entry_there=bool(((d.time == T) & (d.side == rows[i].side)).any()), later_entries_differ=list(full.time[full.time > T]) != list(d.time[d.time > T])))
        print(res[-1], flush=True)
f = OUT / f"lookahead_{which}.csv"; pd.DataFrame(res).to_csv(f, index=False, encoding="utf-8-sig")
