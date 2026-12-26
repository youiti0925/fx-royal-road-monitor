"""54回目 点検役: 先読みの試験。判断の時より後の1分足を、全部でたらめな値(値段の高さも変える)に置き換えて1から作り直し、
それまでの入り(全部の列)が同じかを見る。成績は計算しない。
    python lookahead54.py small <組> <判断の時> <向き> / big <判断の時> <向き>   → 1行を出す。
    python lookahead54.py all    → 小さい波6件(新しい入りから種54で、足の組ごとに1件)と大きい波4件(新しい入りから種54)"""
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT, RES = HERE.parent, HERE.parents[2]


def junk(d, T, names, seed):
    k = np.nonzero((d.t >= pd.Timestamp(T)).values)[0]
    g = np.random.default_rng(seed)
    d = d.copy()
    c = 90 + 20 * g.random() + np.cumsum(g.normal(0, 0.05, len(k)))      # 値段の高さごと変える
    c = np.abs(c - 60) + 60
    o = c + g.normal(0, 0.03, len(k))
    v = dict(o=o, c=c, h=np.maximum(o, c) + g.exponential(0.03, len(k)), l=np.minimum(o, c) - g.exponential(0.03, len(k)))
    for q, name in names.items():
        a = d[name].values.astype(float).copy()
        a[k] = v[q]
        d[name] = a
    return d, len(k)


def norm(r):
    return repr({k: float(v) if isinstance(v, (int, float, np.number)) and not isinstance(v, (bool, np.bool_)) else str(v) for k, v in sorted(r.items()) if k not in ("_row", "Index")})


def small(name, T, side):
    sys.path.insert(0, str(RES / "small_wave/code"))
    import data, rules, run

    def table():
        bars = data.load_bars()
        ctx, pairs = rules.Ctx(bars), {}
        rows = run.candidates_of(bars, name, pairs)
        got, _ = run.evaluate(bars, ctx, name, pairs)
        sp = data.spread_table()
        return rows, [dict(r, target=k) for k in got for r in run.record(bars, ctx, name, got[k], pairs, sp).to_dict("records")]
    r0, a = table()
    read, n = data._read, [0]

    def fake(columns):
        d, n[0] = junk(read(columns), T, dict(o="BidOpen", h="BidHigh", l="BidLow", c="BidClose") if "BidOpen" in columns else dict(c="BidClose"), 541)
        if "AskClose" in columns:
            d.loc[d.t >= pd.Timestamp(T), "AskClose"] = 500.0
        return d
    data._read = fake
    os.environ["SW_CACHE"] = tempfile.mkdtemp(prefix="chk54_", dir=os.environ["TMP54"])
    r1, b = table()
    cut = lambda x, late=False: [norm(r) for r in x if (r["time"] > T if late else r["time"] <= T)]
    print("RES", dict(study="small", ladder=name, decision=T, side=side, replaced_minutes=n[0], candidate_rows=len(cut(r0)), rows_same=cut(r0) == cut(r1),
                      entries_until=len(cut(a)), entries_same=cut(a) == cut(b), entry_there=any(r["time"] == T and r["side"] == side for r in b), later_differs=cut(a, True) != cut(b, True)))


def big(T, side):
    sys.path.insert(0, str(RES / "big_wave/code"))
    import common, rules as Q

    def table(J):
        d = J.choose(False)
        return J.rows, [dict(r._asdict(), rec=str(sorted(J.record(r).items(), key=lambda z: z[0]))) for r in d.itertuples()]
    r0, a = table(Q.load())
    read, n = common.read_m1, [0]

    def fake(year, P):
        d, k = junk(read(year, P), T, dict(o="o", h="h", l="l", c="c"), 541 + year)
        n[0] += k
        return d
    common.read_m1 = fake
    os.environ["TRIPLE2_CACHE"] = tempfile.mkdtemp(prefix="chk54_", dir=os.environ["TMP54"])
    r1, b = table(Q.load())
    cut = lambda x, late=False: [norm(r) for r in x if (r["time"] > T if late else r["time"] <= T)]
    f0, f1 = r0.to_dict("records"), r1.to_dict("records")
    key = lambda x: sorted(cut(x))
    print("RES", dict(study="big", ladder="H4>M5", decision=T, side=side, replaced_minutes=n[0], candidate_rows=len(key(f0)), rows_same=key(f0) == key(f1),
                      entries_until=len(cut(a)), entries_same=cut(a) == cut(b), entry_there=any(r["time"] == T and r["side"] == side for r in b), later_differs=cut(a, True) != cut(b, True)))


def main():
    rng = random.Random(54)
    s = pd.read_csv(OUT / "checks_small.csv", encoding="utf-8-sig")
    s = s[(s.target == "far") & s.new]
    jobs = []
    for name in ("P05", "S3", "S4", "P15", "S2", "S1"):
        r = s[s.ladder == name].iloc[rng.randrange(int((s.ladder == name).sum()))]
        jobs.append(["small", name, r.time, r.side])
    b = pd.read_csv(OUT / "checks_big.csv", encoding="utf-8-sig")
    b = b[(b.ver == "ver1") & b.new].reset_index(drop=True)
    jobs += [["big", b.time[i], b.side[i]] for i in sorted(rng.sample(range(len(b)), 4))]

    def go(j):
        p = subprocess.run([sys.executable, __file__, *j], capture_output=True, text=True)
        got = [x[4:] for x in p.stdout.splitlines() if x.startswith("RES ")]
        if not got:
            print(j, p.stderr[-2000:], flush=True)
            return None
        print(got[0], flush=True)
        return eval(got[0])
    with ThreadPoolExecutor(4) as ex:
        res = [x for x in ex.map(go, jobs) if x]
    pd.DataFrame(res).to_csv(OUT / "lookahead.csv", index=False, encoding="utf-8-sig")
    print("DONE")


if __name__ == "__main__":
    {"small": lambda: small(*sys.argv[2:]), "big": lambda: big(*sys.argv[2:]), "all": main}[sys.argv[1]]()
