"""二番底(売りは二番天井)が少ない原因を数える。zoom.py の決まりを1つずつ外した時の、二番底だけの数。
回数だけ。入った後の値動き・勝ち負けは見ない。USDJPY 2022-01〜2025-06。"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "zoom" / "code"))
import zoom as Z

CASES = {
    "今": {},
    "底2つの差 1.0ATR": dict(tol=1.0), "底2つの差 1.5ATR": dict(tol=1.5), "底2つの差 3ATR": dict(tol=3.0),
    "一番安い所を含まなくてよい": dict(atlow=0),
    "後の底は山谷でなくてよい": dict(rswing=0),
    "首を抜けるまで幅の2倍まで": dict(ext=2.0),
    "左の底がすぐでもよい": dict(gap=0),
    "山谷 左右2本": dict(kp=2),
    "抜けの次の足を待たない": dict(nextbar=0),
    "差1.0・幅2倍": dict(tol=1.0, ext=2.0),
    "損切りの余白なし": dict(buf=0.0),
}


class DB(Z.Scan):
    def inverse_hs(self, t, top, low):
        return iter(())


Z.Scan = DB
rows = []
mk = Z.Market()
for name, p in CASES.items():
    d = Z.find(mk, Z.MAIN, p)
    n = Z.opportunities
    for lab, x in (("4時間→15分", d[d.ladder == "H4>M15"]), ("1時間→15分", d[d.ladder == "H1>M15"])):
        ok = x[x.rr_top >= 2]
        rows.append(dict(case=name, pair=lab, all=len(x), all_opp=n(x), rr2=len(ok), rr2_opp=n(ok),
                         rr_median=round(x.rr_top.median(), 2) if len(x) else None))
        pass
pd.DataFrame(rows).to_csv(HERE / "funnel.csv", index=False)
