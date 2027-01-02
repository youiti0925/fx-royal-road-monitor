import json, numpy as np
exec(open("run.py").read().split("# ---- events")[0])
import pandas as pd
d=json.load(open("result.json"))
idx={int(x):i for i,x in enumerate(t)}
ev_e={f:sorted({e["e"] for e in d["events"] if e["fam"]==f and e["e"] is not None}) for f in ["NFP","CPI","FOMC","ECB"]}
ev_e["ALL"]=sorted(set(sum(ev_e.values(),[])))
allev=set(ev_e["ALL"])
def adv(k):
    ref=c[k-1]; return (h[k]-ref)/PIP,(ref-l[k])/PIP,(h[k]-ref)/atr[k-1],(ref-l[k])/atr[k-1]
out={}
for f,es in ev_e.items():
    def share(ks):
        a=np.array([adv(k) for k in ks])
        r={str(x):float((a[:,:2]>=x).mean()) for x in (10,20,30,50)}
        z=a[:,2:]; z=z[~np.isnan(z[:,0])]; r["2atr"]=float((z>=2).mean()); return r
    ev_=share(es)
    hrs=[hour[e] for e in es]; base={}
    for hr in set(hrs):
        base[hr]=share([k for k in range(1,n) if hour[k]==hr and k not in allev and t[k]-t[k-1]==3600])
    out[f]=dict(ev=ev_,ord={key:float(np.mean([base[hr][key] for hr in hrs])) for key in ev_},n=len(es))
json.dump(out,open("adverse.json","w"))
print(json.dumps(out))
