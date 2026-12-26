"""点検(52回目): K28(抜け = 終値の幅 + 次の足の続き)の当て方を変えた時の小さい波の回数。成績は計算しない。
 base      今の作り
 off       戻りの入りに次の足の続きを求めない(A122 off。抜けは今のまま)
 color     戻りだけ、次の足は「入る向きの色で閉じる」だけでよい(抜けた足の終値より先でなくてよい)
 valid     今の続きの決まりで、続かなかった抜けは「まだ抜けていない」と数え、その後の抜けを見る(K28 の字のとおり)
 valid_off valid と、戻りは続きを求めない(=最初の抜けのまま)は同じ物にならないので数えない
 buildup   今の作り + 戻りにも「ため」(同じ文の「ビルドアップ前提があるか」)を求める"""
import sys, pickle
from multiprocessing import get_context
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; OUT = HERE.parent
CODE = HERE.parents[2] / "small_wave/code"
sys.path.insert(0, str(CODE))
import numpy as np, pandas as pd
import candidates as C, choose, data, rules, run, shapes, values as V

cont0, buildup0 = C.continued, rules.buildup_ok


def cont_until(D, idx, t):
    """idx の抜けの足のうち、次の足が t 以前にあって続いた物があるか。"""
    return any(j + 1 <= t and cont0(D, int(j)) for j in idx)


def patch_valid():
    C.any_broke = lambda D, i, t, level: cont_until(D, i + np.nonzero(D.c[i:t] > level + V.num("A17") * D.a[i:t])[0], t)
    src = (CODE / "candidates.py").read_text(encoding="utf-8")
    old = "if len(k) and (c[k] >= h[n1] + m * (k - n1) + brk * a[k]).any():"
    assert src.count(old) == 1
    a = src.index("def hs_breaks"); b = src.index("# ----", a)
    exec(src[a:b].replace(old, "if len(k) and _cu(D, k[c[k] >= h[n1] + m * (k - n1) + brk * a[k]], t):"), C.__dict__ | {}, ns := {})
    f = ns["hs_breaks"]; g = dict(C.__dict__, _cu=cont_until)
    import types
    C.hs_breaks = types.FunctionType(f.__code__, g, "hs_breaks")
    s2 = (CODE / "shapes.py").read_text(encoding="utf-8")
    old = "if (c[s:t] > U(xs) + BRK * a[s:t]).any():"
    assert s2.count(old) == 1
    new = "if any(c[j + 1] > c[j] and c[j + 1] > self.o[j + 1] for j in s + np.nonzero(c[s:t] > U(xs) + BRK * a[s:t])[0]):"
    ns2 = {"np": np, "V": V}
    exec(s2.replace(old, new), ns2)
    base = ns2["Detector"]

    class Det(base):
        def __call__(self, h, l, c, a, *k):
            self.o = OPEN[id(c)]
            return super().__call__(h, l, c, a, *k)
    C.shapes = types.SimpleNamespace(Detector=Det, swing_pivots=shapes.swing_pivots)


OPEN = {}


def one(name):
    bars = data.load_bars(); ctx = rules.Ctx(bars); P = C.Pair(bars, name); ts = C.scan_times(P); out = {}
    for s in (1, -1):
        OPEN[id(P.D[s].c)] = P.D[s].o

    def gen():
        rows = []
        for part in ("line", "hs"):
            n, r = C.generate(P, ts, part); rows += n + r
        rows.sort(key=lambda r: (r["time"], r["side"], r["form"], r["etype"]))
        return rows
    ev = lambda rows: {k: pd.DataFrame(v) for k, v in (setattr(run, "candidates_of", lambda *a: rows), run.evaluate(bars, ctx, name, {name: P}))[1][0].items()}
    rows = gen(); out["base"] = ev(rows)
    rules.buildup_ok = lambda D, r: buildup0(D, r) if r["etype"] == "抜け" else rules.buildup(D, r["break_i"])[0]
    out["buildup"] = ev(rows); rules.buildup_ok = buildup0
    V.V["A122"] = "off"; off = gen(); V.V["A122"] = "on"
    out["off"] = ev(off)
    keep = lambda r: r["etype"] == "抜け" or P.D[r["s"]].c[r["break_i"] + 1] > P.D[r["s"]].o[r["break_i"] + 1]
    out["color"] = ev([r for r in off if keep(r)])
    patch_valid()
    out["valid"] = ev(gen())
    return name, out


if __name__ == "__main__":
    with get_context("fork").Pool(4, maxtasksperchild=1) as p:
        got = dict(p.map(one, ["P05", "S3", "S4", "P15", "S2", "S1", "S6"], chunksize=1))
    pickle.dump(got, open(sys.argv[1], "wb"))
    rows = []
    for v in ("base", "off", "color", "valid", "buildup"):
        for tg in ("far", "near"):
            d = choose.pool({n: got[n][v][tg] for n in got}); c = d.etype.value_counts()
            rows.append(dict(version=v, target=tg, 抜け=int(c.get("抜け", 0)), 戻り=int(c.get("戻り", 0)), 合計=len(d), 足の組の合計=sum(len(got[n][v][tg]) for n in got)))
    t = pd.DataFrame(rows); t.to_csv(OUT / "k28_small.csv", index=False, encoding="utf-8-sig"); print(t.to_string(index=False))
