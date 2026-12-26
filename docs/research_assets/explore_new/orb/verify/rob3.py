from v import *
import itertools
df=load(); EV=evdays(); D=Data(df)
MONTHS=sorted(set(D.month)); NM=len(MONTHS); mix={m:i for i,m in enumerate(MONTHS)}
rng=np.random.default_rng(11)
FLS=list(itertools.product([0,1],repeat=3))
cnt=dict(iidR=0,iidP=0,iidRneg=0,iidPneg=0,tR=0); rows={}
for sname in SESS:
    I=dayinfo(D,sname,EV); sig=signals(D,sname,I)
    for mode in ("break","fade"):
        for ex in RR:
            T=trades(D,sname,I,sig,mode,ex)
            for fl in FLS:
                X=[x for x in T if passes(I[x["d"]],x["sb"],fl)]
                R=np.array([x["R"] for x in X]); P=np.array([x["pips"] for x in X]); n=len(R)
                ix=rng.integers(0,n,(2000,n))
                cR=np.percentile(R[ix].mean(1),[2.5,97.5]); cP=np.percentile(P[ix].mean(1),[2.5,97.5])
                cnt["iidR"]+=cR[0]>0; cnt["iidP"]+=cP[0]>0; cnt["iidRneg"]+=cR[1]<0; cnt["iidPneg"]+=cP[1]<0
                rows[f"{sname}|{mode}|{ex}|{''.join(map(str,fl))}"]=dict(n=n,R=R.mean(),tR=R.mean()/(R.std(ddof=1)/np.sqrt(n)),iidR_lo=cR[0],iidR_hi=cR[1],P=P.mean(),tP=P.mean()/(P.std(ddof=1)/np.sqrt(n)),iidP_lo=cP[0],iidP_hi=cP[1])
print("iid trade-level bootstrap counts:",cnt)
r=pd.DataFrame(rows).T
pd.set_option("display.width",250)
print(r.loc[["LDN|break|S1|010","LDN|break|S1|011","LDN|break|S2|011","NY|fade|S1|000","NY|fade|S2|010","LDN|break|S1|000"]].round(3).to_string())
print("cells with tR>1.96:",(r.tR>1.96).sum(),"tP>1.96",(r.tP>1.96).sum(),"tR<-1.96",(r.tR<-1.96).sum(),"tP<-1.96",(r.tP<-1.96).sum())
I=dayinfo(D,"LDN",EV); sig=signals(D,"LDN",I); T=trades(D,"LDN",I,sig,"break","S1"); X=[x for x in T if passes(I[x["d"]],x["sb"],(0,1,0))]
t=pd.DataFrame(X)[["d","s","R","pips","risk","why"]]; print(t.sort_values("pips",ascending=False).head(8).round(2).to_string())
print("010: mean pips excl. top5 pips trades %.2f ; mean R excl same %.3f; mean R of trades with risk<=30 pips %.3f (n=%d)"%(t.pips.sort_values()[:-5].mean(),t.sort_values("pips").R[:-5].mean(),t[t.risk<=30].R.mean(),(t.risk<=30).sum()))
print("monthly R sums 010:",t.groupby(t.d.str[:7]).R.sum().round(2).to_dict())
