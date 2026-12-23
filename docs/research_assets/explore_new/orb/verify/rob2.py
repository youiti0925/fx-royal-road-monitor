from v import *
import v as V
df=load(); EV=evdays()
MONTHS=sorted(set(df.t_utc.dt.strftime("%Y-%m"))); NM=len(MONTHS); mix={m:i for i,m in enumerate(MONTHS)}
SUB=[("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")]
rng=np.random.default_rng(7)
BW=np.stack([np.bincount(rng.integers(0,NM,NM),minlength=NM) for _ in range(2000)]).astype(float)
def boot(m,x):
    s=np.bincount(m,x,NM); c=np.bincount(m,minlength=NM); den=BW@c; ok=den>0
    return np.percentile((BW@s)[ok]/den[ok],[2.5,97.5])
def wil(w,n,z=1.96):
    p=w/n; q=1+z*z/n; c=(p+z*z/2/n)/q; hw=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/q; return c-hw,c+hw
def cell(D,sname,mode,ex,fl,**kw):
    I=dayinfo(D,sname,EV); sig=signals(D,sname,I); T=trades(D,sname,I,sig,mode,ex,**kw)
    return [x for x in T if passes(I[x["d"]],x["sb"],fl)]
def desc(X):
    P=np.array([x["pips"] for x in X]); R=np.array([x["R"] for x in X]); mo=np.array([x["month"] for x in X]); m=np.array([mix[a] for a in mo])
    return P,R,mo,m
D=Data(df)
KEYS=[("LDN","break","S1",(0,1,0)),("LDN","break","S1",(0,1,1)),("LDN","break","S2",(0,1,1)),("LDN","break","S1",(0,0,0)),("LDN","break","S1",(0,0,1)),("LDN","break","S3",(0,1,1)),("NY","fade","S1",(0,0,0)),("NY","fade","S2",(0,1,0))]
for key in KEYS:
    X=cell(D,*key); P,R,mo,m=desc(X); n=len(P); w=(P>0).sum()
    aw=P[P>0].mean(); al=-P[P<=0].mean()
    risk=np.array([x["risk"] for x in X])
    be_shape=np.mean([(r+0.5)/(RR[key[2]]*r+r+0.5) for r in risk])
    pc=boot(m,P); rc=boot(m,R)
    bym=pd.Series(P).groupby(mo).sum(); byR=pd.Series(R).groupby(mo).sum()
    sides=np.array([x["s"] for x in X])
    eq=np.r_[0,np.cumsum(R)]; dd=(np.maximum.accumulate(eq)-eq).max()
    st=cur=0
    for p in P: cur=cur+1 if p<=0 else 0; st=max(st,cur)
    print("\n==",key,"n",n,"win %.1f%% wilson [%.1f,%.1f] BE shape %.1f%% BE real %.1f%%"%(100*w/n,*[100*a for a in wil(w,n)],100*be_shape,100*al/(al+aw)))
    print("  pips %.2f [%.2f,%.2f]  R %.3f [%.3f,%.3f]  PF %.2f  median risk %.1f pips  maxDD %.1fR streak %d worst %.2fR  n<-1.2R %d"%(P.mean(),*pc,R.mean(),*rc,P[P>0].sum()/-P[P<0].sum(),np.median(risk),dd,st,R.min(),(R<-1.2).sum()))
    print("  sub pips",[round(P[(mo>=a)&(mo<=b)].mean(),2) for a,b in SUB],"sub R",[round(R[(mo>=a)&(mo<=b)].mean(),3) for a,b in SUB],"sub n",[int(((mo>=a)&(mo<=b)).sum()) for a,b in SUB])
    print("  best month",bym.idxmax(),"%.1f pips of total %.1f (share %.0f%%); without best month mean pips %.2f; without best 2 months %.2f; months positive %d/%d"%(bym.max(),P.sum(),100*bym.max()/P.sum(),(P.sum()-bym.max())/(n-(mo==bym.idxmax()).sum()),(P.sum()-bym.nlargest(2).sum())/(n-np.isin(mo,bym.nlargest(2).index).sum()),(bym>0).sum(),len(bym)))
    print("  long n %d mean %.2f | short n %d mean %.2f"%((sides==1).sum(),P[sides==1].mean(),(sides==-1).sum(),P[sides==-1].mean()))
    top=np.sort(P)[::-1]; print("  top5 trades sum %.1f of total %.1f; why:"%(top[:5].sum(),P.sum()),pd.Series([x["why"] for x in X]).value_counts().to_dict(),"same-bar",sum(x["same"] for x in X))
    # stresses
    out=[]
    for extra in (0.3,0.6,1.0):
        P2=desc(cell(Data(df,extra_cost=extra),*key))[0]; out.append("spread+%.1f: %.2f"%(extra,P2.mean()))
    print("  cost stress mean pips:",out)
# target must be penetrated by one grid step (touch != fill): emulate by shrinking highs/lows towards target? simpler: patch sim
src=open("v.py").read().replace("ht = H>=tgt","ht = H>=tgt+1.2*PIP").replace("ht = L<=tgt","ht = L<=tgt-1.2*PIP")
ns={}; exec(compile(src,"v_pen","exec"),ns)
D2=ns["Data"](df)
for key in KEYS:
    I=ns["dayinfo"](D2,key[0],EV); sig=ns["signals"](D2,key[0],I); T=ns["trades"](D2,key[0],I,sig,key[1],key[2]); X=[x for x in T if passes(I[x["d"]],x["sb"],key[3])]
    P,R,mo,m=desc(X); print("target needs 1.2-pip penetration:",key,"pips %.2f [%.2f,%.2f] R %.3f"%(P.mean(),*boot(m,P),R.mean()),"sub",[round(P[(mo>=a)&(mo<=b)].mean(),2) for a,b in SUB])
