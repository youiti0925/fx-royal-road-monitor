"""python -B funnel.py : counts only (no results): where M15/H1 shapes drop out. Diagnostic added after PREREG, before any P&L was seen; changes no rule."""
from ls import *
W=LSWorld(); rows=[]; h4=W.B["H4"]; S=W.S4
for tf in TFS:
    b=W.B[tf]; h,l,c,a=(b[q] for q in "hlca"); opened=np.searchsorted(h4["end"],b["start"],side="right")
    F={}; seen=set()
    def add(k,key): F.setdefault(k,set()).add(key)
    for t,P in enumerate(M["reversal"](b,K)):
        if len(P)<3: continue
        typ,i2,p2,known=P[-1]; sg=1 if typ=="L" else -1; i1,p1=P[-3][1],P[-3][2]; neck=P[-2][2]
        key=(sg,i1,i2)
        add("0 three marks",key)
        if not abs(p1-p2)<=0.5*a[i2]: continue
        add("1 two lows within .5a",key)
        k1=int(opened[i1])
        if k1<14: continue
        A=h4["a"][k1-1]
        B=[x for x in S[k1] if x[3]==sg and x[1]-.25*A<=p1<=x[2]+.25*A and x[1]-.25*A<=p2<=x[2]+.25*A]
        if not B: continue
        add("2 at a band of right role",key)
        good=[]
        for comp,lo,hi,_ in B:
            zl,zh=lo-.25*A,hi+.25*A; o=np.flatnonzero((c[:i1]>zh)|(c[:i1]<zl))
            if len(o) and sg*(c[o[-1]]-(zh if sg>0 else zl))>0: good.append(comp)
        if not good: continue
        add("3 correct side",key)
        u=np.flatnonzero(sg*(c[i2+1:t+1]-neck)>.3*a[i2+1:t+1])
        if len(u):
            add("4 broke neckline (eventually seen while L2 last)",key)
            if i2+1+u[0]+1<known: add("x broke before L2 known",key)
    r=dict(tf=tf, **{k:len(v) for k,v in sorted(F.items())}, signals=len(W.ls[tf]), broke_before_known=W.diag[tf]['broke_before_known']); rows.append(r); print(r)
pd.DataFrame(rows).to_csv(HERE/'tables/funnel.csv', index=False)
