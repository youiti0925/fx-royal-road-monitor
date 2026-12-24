import numpy as np, nobuy as n
from nobuy import *
P=params(interv_block=False); bars,states,ix=fs.prepare(P)
mb={k:mirror(v) for k,v in bars.items()}
F={"up":"down","down":"up","range":"range","unknown":"unknown"}
for tf in ("H1","D","W","H4"):
    if tf=="H4": st,sn,ext,sub=push_states(mb[tf],P.k_h4); print("ext diff",int((ext!=ix["ext"]).sum()),"sub diff",int((sub!=ix["sub"]).sum()))
    else: st,sn=dow_states(mb[tf],P.k_htf)
    o,osn=states[tf]
    sd=sum(F[a]!=b for a,b in zip(o,st))
    nd=sum(sorted((i,"L" if t=="H" else "H",-p) for t,i,p in x[-24:])!=sorted((i,t,p) for t,i,p in y[-24:]) for x,y in zip(osn,sn))
    from common import pivot_flags
    k=P.k_h4 if tf=="H4" else P.k_htf
    hi,lo=pivot_flags(bars[tf].h.values,bars[tf].l.values,k)
    print(tf,"state diff",sd,"of",len(o),"swing list diff",nd,"outside-bar pivots",int((hi&lo).sum()))
