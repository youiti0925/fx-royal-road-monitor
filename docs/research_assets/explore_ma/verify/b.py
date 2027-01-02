import pickle,numpy as np,json,pandas as pd
D=pickle.load(open("res_repo.pkl","rb")); d=D["res"]; month=D["month"]; ts=D["ts"]
J=json.load(open("../part_b.json"))
months=sorted(set(month)); mi={m:i for i,m in enumerate(months)}
rng=np.random.default_rng(5)
def full(k):
    tr=sorted(d[k],key=lambda x:(x[6],x[0]))
    R=np.array([x[2] for x in tr]); P=np.array([x[3] for x in tr]); em=np.array([mi[month[x[0]+1]] for x in tr])
    s=np.bincount(em,R,len(months)); c=np.bincount(em,minlength=len(months))
    B=rng.integers(0,len(months),(10000,len(months))); den=c[B].sum(1); ci=np.percentile(s[B].sum(1)[den>0]/den[den>0],[2.5,97.5])
    w=(P>0).sum(); n=len(R); z=1.959964; p=w/n; dn=1+z*z/n; ctr=(p+z*z/(2*n))/dn; hw=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/dn
    st=cur=0
    for x in P: cur=cur+1 if x<=0 else 0; st=max(st,cur)
    eq=np.r_[0,np.cumsum(R)]; dd=(np.maximum.accumulate(eq)-eq).max()
    pf=P[P>0].sum()/-P[P<0].sum()
    sub=[]
    for lo,hi in(("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")):
        x=np.array([r for r,t in zip(R,tr) if lo<=month[t[0]+1]<=hi]); sub.append((len(x),round(x.mean(),3) if len(x) else None))
    tail=[(str(pd.Timestamp(ts[t[0]+1],unit="s")),round(t[2],2),t[5],t[1]) for t in tr if t[2]<-1.2]
    return dict(n=n,wil=(round(ctr-hw,3),round(ctr+hw,3)),ci=ci.round(3).tolist(),streak=st,dd=round(dd,1),pf=round(pf,2),worst=round(R.min(),2),best=(months[s.argmax()],round(s.max(),1),round(R.sum(),1)),sub=sub,tail=tail)
for k in ["P_TOUCH|SMA20|F1|X20","P_TOUCH|SMA20|F2|X30","P_TOUCH|SMA20|F1|XS2","P_REJECT|SMA20|F1|X30","P_TOUCH|SMA20|F0|X20"]:
    m=full(k); o=J["main"][k]
    print(k); print(" mine",m)
    print(" op  ",dict(n=o["n"],wil=np.round(o["wilson"],3).tolist(),ci=np.round(o["R_ci"],3).tolist(),streak=o["streak"],dd=round(o["dd"],1),pf=round(o["pf"],2),worst=round(o["worst"],2),best=(o["best_name"],round(o["best_month"],1),round(o["totR"],1)),sub=[(v["n"],round(v["R"],3)) for v in o["sub"].values()],tail=o["tail"]))
# global counts over 72 main cells (mine)
main=[k for k in d if not k.startswith(("C|","E|"))]
pos=sum(np.mean([x[2] for x in d[k]])>0 for k in main if d[k]); wb=sum(np.mean([x[3]>0 for x in d[k]])>np.mean([x[4] for x in d[k]]) for k in main if d[k])
def subpos(k):
    r=[]
    for lo,hi in(("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")):
        x=[t[2] for t in d[k] if lo<=month[t[0]+1]<=hi]; r.append(len(x)>0 and np.mean(x)>0)
    return r
sp=np.array([subpos(k) for k in main])
print("main cells",len(main),"R>0",pos,"win>be",wb,"sub pos P1,P2,P3",sp.sum(0),"all three",sp.all(1).sum())
cnt=[(k,len(d["C|"+k])) for k in main if "|F0|" not in k]
better=sum(np.mean([x[2] for x in d[k]])>np.mean([x[2] for x in d["C|"+k]]) for k,n in cnt if n>0)
print("counter cells with n>0",sum(n>0 for k,n in cnt),"trend better than counter",better)
