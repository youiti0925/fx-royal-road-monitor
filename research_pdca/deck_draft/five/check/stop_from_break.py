"""損切り未到達を「支えができてから」で数え直す: 線があれば抜けの次の足から、線が無ければ前の山から。判断の足まで。成績は計算しない。"""
import sys; sys.dont_write_bytecode = True
import pandas as pd, own
X = pd.read_csv("own_moments.csv.gz"); m = own.load(); rows = []
for tf in (15, 5):
    d = own.agg(m, tf); S = {s: own.S(d, s) for s in (1, -1)}; x = X[X.tf == tf].copy()
    ok = []
    for r in x.itertuples():
        s = S[r.side]; f = r.p-r.brk_gap+1 if r.line else r.swing; ok.append(s.l[f:r.i+1].min() > s.l[r.p]-.5*s.a[r.p])
    x["ok"] = ok; y = x[x.ok]; T = lambda z, n: rows.extend(own.tab(z, n, tf, 874, 176))
    T(y, "損切り未到達(支えができてから)")
    P = y.pa & y.anyline; T(y.assign(n=1+y.line.astype(int)+y.ma+y.osc+P), "+値動きは線の上だけ")
    G = y.line & (y.brk_gap > 2); T(y.assign(n=1+G.astype(int)+y.ma+y.osc+P), "+抜けの直後2本以内は戻りと数えない")
    T(y.assign(n=1+G.astype(int)+y.ma+y.osc+(y.bullpin & y.anyline)), "+下ヒゲ陽線だけ(18枚目の字)")
    T(y.assign(n=1+G.astype(int)+(y.ma & y.notpierced)+y.osc+P), "+値動きは線の上、直後除く、EMA突き抜けなし")
    z = y[y.n >= 4]; print(tf, "4+ clean: ma n5", z.ma.mean(), "gap<=2", (z.line & ~G).mean(), "gap median", z.brk_gap[z.line].median(), "above prev", z.above_prev.mean())
r = pd.DataFrame(rows); r.to_csv("own_counts_final.csv", index=False, encoding="utf-8-sig"); print(r.to_string())
