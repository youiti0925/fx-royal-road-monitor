import sys; sys.path.insert(0,"..")
import numpy as np, common
src=open("../part_b.py").read()
head=src.split("# eligibility of entry bar k+1")[0].replace("b=load()","b=LOADER()")
def run(N):
    full=common.load()
    g={"LOADER":(lambda: full if N is None else full.slice(0,N))}
    exec(head,g)
    out={}
    for f in("F1","F2"):
        for s in(1,-1): out[(f,s)]=g["FILT"][(f,s)]
    for kd in("P_TOUCH","P_REJECT"):
        for m in g["MAS"]:
            for s in(1,-1): out[(kd,m,s)]=g["trig"](kd,m,s)
    out["atr"]=g["a"]; out["h4s"]=g["h4s"]; out["d1s"]=g["d1s"]
    return out
F=run(None)
for N in(3000,5003,6789):
    P=run(N); bad=0
    for k in P:
        a,b=P[k],F[k][:N]
        if a.dtype==bool: bad+=int((a!=b).sum())
        else: bad+=int((~((a==b)|(np.isnan(a)&np.isnan(b)))).sum())
    print("prefix",N,"values differing from full-sample run:",bad)
