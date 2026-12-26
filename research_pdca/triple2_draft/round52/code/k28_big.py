"""点検(52回目): 大きい波で、K28 の当て方と、線の数え方を変えた時の回数。成績は計算しない。"""
import sys, types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; OUT = HERE.parent; CODE = HERE.parents[2] / "big_wave/code"
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(HERE))
import numpy as np, pandas as pd
import finder as F, rules as Q, record as Rc, shapes as S
import lines_big as LB

rows = []
def show(lab, J, **kw):
    for sell in (False, True):
        d = J.choose(sell, **kw)
        rows.append(dict(version=lab, sell="版2" if sell else "版1", 入り=len(d), 機会=len(set(Q.opportunities(d))), 戻り=int(d.kind.isin(Rc.RETURNS).sum()), 向きが逆=int(sum(J.record(r)["favour"]["H4"] == -1 for r in d.itertuples()))))
        print(rows[-1], sorted(d.time.str[2:16]), flush=True)

J = Q.load(); show("base", J); show("K28を戻りに当てない", J, k28=False)
c0 = Q.continues
def color(book, r):
    e = book.side[1 if r.side == "long" else -1]["E"]; m = int(r.brk_i)
    return m + 1 < len(e) and bool(e.c.iat[m + 1] > e.o.iat[m + 1])
Q.continues = color; show("戻りは次の足の色だけ", J); Q.continues = c0

# 戻りにも「ため」
b0 = Q.RULES["K27"]; Q.RULES["K27"] = lambda r, x, ind: x["buildup"]; show("戻りにもため", J); Q.RULES["K27"] = b0

# 悪い線を外す: 逆側・割れたままの線は数えない。2番の質問は、損切り側・首の線・転換の線・斜めの支えだけ(利確の線は数えない)
one0 = Rc.one
for neck_counts, lab in ((True, "悪い線を外す(首の線は可)"), (False, "悪い線を外す(首の線も不可)")):
    def one(book, r):
        x = one0(book, r); z = LB.look(book, r.__class__(*r)._replace(**{}) if False else types.SimpleNamespace(**dict(r._asdict(), stop=r.stop3)), x)
        import json
        ok = [f for f, g in zip(x["flips"], json.loads(z["flips"])) if not g["wrong_side"] and not g["still_broken"]]
        x = dict(x, flips=ok, axis_c=bool(ok), line_below=z["line_word"], drawable=bool(z["line_word"] or (neck_counts and z["neck_touches"] >= 3)))
        x["eight"] = Rc.eight_items(x); x["five"] = Rc.five_axes(x); x["six"] = Rc.six_questions(x)
        return x
    J.cache = {}; Rc.one = one; show(lab, J); Rc.one = one0; J.cache = {}

# K28 の字のとおり: 次の足が続かなかった抜けは、まだ抜けていない
src = (CODE / "finder.py").read_text(encoding="utf-8")
def rep(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)
src = rep(src, "if np.nanmax(np.r_[cm[b0:t] - line(np.arange(b0, t)), -np.inf]) >= 0:",
          "if any(c[j + 1] > c[j] and c[j + 1] > X.o[j + 1] for j in b0 + np.nonzero(cm[b0:t] - line(np.arange(b0, t)) >= 0)[0]):")
src = rep(src, "            if brk is not None:                              # 直し2",
          "            if brk is not None and t == brk['m'] + 1 and not (c[t] > c[t - 1] and c[t] > X.o[t]):\n                brk = None\n            if brk is not None:                              # 直し2")
src = rep(src, "            if wait is not None:                             # 抜けた上の線",
          "            if wait is not None and t == wait['m'] + 1 and not (c[t] > c[t - 1] and c[t] > X.o[t]):\n                wait = None\n            if wait is not None:                             # 抜けた上の線")
src = rep(src, "hit = S.detect(h, l, c, a,", "S.O = X.o\n            hit = S.detect(h, l, c, a,")
ssrc = (CODE / "shapes.py").read_text(encoding="utf-8")
ssrc = rep(ssrc, "over = np.nonzero(c[s:t] > U(xs) + BRK * a[s:t])[0] + s",
           "over = np.array([j for j in np.nonzero(c[s:t] > U(xs) + BRK * a[s:t])[0] + s if c[j + 1] > c[j] and c[j + 1] > O[j + 1]], int)")
ssrc = rep(ssrc, "or c[t - 1] > U(t - 1):", ":")
m2 = types.ModuleType("shapes_v"); m2.__file__ = str(CODE / "shapes.py"); exec(ssrc, m2.__dict__)
m = types.ModuleType("finder_v"); m.__file__ = str(CODE / "finder.py"); exec(src, m.__dict__); m.S = m2
P, bars, _, rr = m.load()
show("続かない抜けは数えず次を見る", Q.Judge(P, bars, rr))
pd.DataFrame(rows).to_csv(OUT / "k28_big.csv", index=False, encoding="utf-8-sig")
