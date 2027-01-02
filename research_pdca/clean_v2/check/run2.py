import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import mine
from mine import *
D = Data(load())
th = pd.read_csv(Path(__file__).parent.parent/"tables/trades_v2.csv", parse_dates=["time"])
for name,ke,low,endonly,bonus in (("mine",0,0,0,0),("+used by end bar only",1,0,0,0),("+mid from low bar",1,1,0,0),("+X1 skip only on final target",1,1,1,0),("+target gap only on fill minute",1,1,1,1)):
    mine.KEY_E[0]=ke; mine.MID_LOWBAR[0]=low; mine.X1_END_ONLY[0]=endonly
    V,kept=base(D); out=[name]
    for X in ("X0","X1","X2"):
        r={}
        for v,e in kept:
            t=trade(D,e,X,bonus=bool(bonus))
            if t: r[(pd.Timestamp(e["T"]),e["s"])]=(t["pips"],year(e["T"]))
        b={(x.time,x.s):x.pips for x in th[th.exit==X].itertuples()}
        both=set(r)&set(b)
        out.append((X,[sum(1 for v in r.values() if v[1]==y) for y in (1,2)],[round(sum(v[0] for v in r.values() if v[1]==y)) for y in (1,2)],
                    "matched",len(both),"missing",len(set(b)-set(r)),"extra",len(set(r)-set(b)),"pipdiff",sum(abs(r[k][0]-b[k])>.15 for k in both)))
    print(*out,sep="\n  ")
