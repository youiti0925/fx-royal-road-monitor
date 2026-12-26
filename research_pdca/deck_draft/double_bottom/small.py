"""小さい波(5分足で入る)で、AI の決まり2つを外した時の回数。1分足の組は入れない。回数だけ。"""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from total import HERE, Z

PAIRS = (("H1", "M5"), ("M15", "M5"))


def one(a):
    name, p = a
    mk = Z.Market()
    b, days = mk.bars("M5"), mk.trading_days()
    d = Z.find(mk, PAIRS, p)
    s = d.side.map({"long": 1, "short": -1})
    ext = [(b.h[x + 1:i + 1].max() if k > 0 else -b.l[x + 1:i + 1].min()) for x, i, k in zip(d.top_i, d.i, s)]
    d = d[(pd.Series(ext, index=d.index) <= s * d.top_price + 1e-9) & (d.rr_top >= 2)]
    r = []
    for lab, x in (("1時間→5分", d[d.ladder == "H1>M5"]), ("15分→5分も合わせて", d)):
        x = x.drop_duplicates(["side", "time", "entry", "stop"])
        w = x[(x.entry - x.stop).abs() < 0.10]
        r.append(dict(case=name, pair=lab, entries=len(x), opp=Z.opportunities(x), opp_day=round(Z.opportunities(x) / days, 2), under10pips=len(w)))
    return r


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex:
        t = pd.DataFrame([r for rs in ex.map(one, [("今", {}), ("2つ外す", dict(atlow=0, rswing=0))]) for r in rs])
    t.to_csv(HERE / "small.csv", index=False)
    print(t.to_string(index=False))
