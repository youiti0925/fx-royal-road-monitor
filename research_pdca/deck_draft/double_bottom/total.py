"""反転の型ぜんぶ(二番底+逆三尊、売りは鏡)の回数。二番底を減らしていた決まりを外した時。
点検で出た2つの間違いは直して数える: 同じ注文の重なり、押しがもう終わった後の入り。回数だけ。"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "zoom" / "code"))
import zoom as Z

WEEKS = (Z.LIMIT - Z.COUNT_FROM).days / 7
CASES = {"今": {}, "型が一番安い所を含まなくてよい": dict(atlow=0), "底の差1.0ATR": dict(tol=1.0),
         "両方": dict(atlow=0, tol=1.0), "後の底は山谷でなくてよい": dict(rswing=0), "3つとも": dict(atlow=0, tol=1.0, rswing=0)}


def clean(mk, d):
    s = d.side.map({"long": 1, "short": -1})
    b = mk.bars("M15")
    ext = pd.Series([(b.h[a + 1:i + 1].max() if k > 0 else -b.l[a + 1:i + 1].min()) for a, i, k in zip(d.top_i, d.i, s)], index=d.index)
    d = d[ext <= s * d.top_price + 1e-9]                       # 押しが始まった高値をもう越えた後の入りは数えない
    return d


def one(item):
    name, p = item
    mk = Z.Market()
    d = clean(mk, Z.find(mk, Z.MAIN, p))
    d = d[d.rr_top >= 2]
    out = []
    for lab, x in (("4時間→15分", d[d.ladder == "H4>M15"]), ("合わせて", d)):
        x = x.drop_duplicates(["side", "time", "entry", "stop"])
        db = x[x.pattern == "DB"]
        opp = Z.opportunities(x)
        out.append(dict(case=name, pair=lab, entries=len(x), opp=opp, opp_week=round(opp / WEEKS, 2), db_entries=len(db), db_opp=Z.opportunities(db)))
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex:
        rows = [r for rs in ex.map(one, CASES.items()) for r in rs]
    t = pd.DataFrame(rows)
    t.to_csv(HERE / "total.csv", index=False)
    print(t.to_string(index=False))
