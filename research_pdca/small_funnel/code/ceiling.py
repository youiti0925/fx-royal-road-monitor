"""参考(案ではない): 型と線の AI の数を全部いちばん緩い側にした時の上限。資料と所有者の数は変えない。勝ち負けは見ない。"""
from base import *

P = dict(neckmax=0, head=0.0, headmin=0, leftlow=0, kp=2, rpiv=0, gap=0, ext=4.0, first=0, heads=12, rwait=4.0, away=0.0,
         touch=0.6, lk=2, ltol=1.0, look=250, back=1.0, wait=96, bounce=6, lboth=1)
mk = market()
days = mk.span()[0]
fr = []
for lad in LADDERS:
    p = CACHE / f"ceil_{lad[0]}.pkl"
    if not p.exists():
        S.find(mk, *lad, P, METHODS).to_pickle(p)
    fr.append(pd.read_pickle(p))
rows = []
for name, ms in (("反転+線", NOFLAG), ("反転+線+旗", FLAG)):
    d = total(fr, ms)
    rows.append(dict(case="参考: AI の数を全部緩い側", methods=name, entries=len(d), opportunities=T.opps(d),
                     entries_per_day=round(len(d) / days, 3), opp_per_day=round(T.opps(d) / days, 3), owner_goal=GOAL))
pd.DataFrame(rows).to_csv(HERE / "tables/ceiling.csv", index=False, encoding="utf-8-sig")
print(pd.DataFrame(rows).to_string(index=False))
