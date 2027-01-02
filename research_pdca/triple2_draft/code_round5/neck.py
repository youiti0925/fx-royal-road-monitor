"""大きい波の判断の足: 型のネックと底が、波のどの深さにあるか(判断の足までの値だけ)。"""
import json
from nobuy import *
P=params(); bars,states,ix=fs.prepare(P); df,_=fs.find(P,bars,states,ix,streams=("big",))
for side,_,ja in SIDES:
    d=df[(df.side==side)]
    rng=d.fib_end-d.fib_start
    nk=(d.fib_end-d.neck_at_break)/rng*100
    low=d.points.map(lambda s:[v for _,v in json.loads(s)])
    ext=low.map(min if side=="long" else max)
    dp=(d.fib_end-ext)/rng*100
    x=d.reason_fib
    print(ja,len(d),"arrived",int(x.sum()),"neck depth% q",nk[x].quantile([0,.25,.5,.75,1]).round(1).tolist(),
          "pattern extreme depth% q",dp[x].quantile([0,.25,.5,.75,1]).round(1).tolist(),
          "pattern extreme >=50%:",int((dp[x]>=50).sum()),"; periods", d[x].fib_end_h4.nunique(),
          "; wave yen med",round(float(rng.abs().median()),2),"; 8 count>=2 combos",d[d.reason_count>=2].combo.value_counts().to_dict())
    print(d[d.reason_count>=2][["decision_close_utc","combo","enter","skip","retrace_pct"]].to_string(index=False) if side=="long" else "")
