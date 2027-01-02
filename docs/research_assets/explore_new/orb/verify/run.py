from v import *
df=load(); assert df.t_utc.max()<CUT; print("rows",len(df),df.t_utc.min(),df.t_utc.max())
raw=pd.read_csv(CSV); tt=pd.to_datetime(raw.t_utc,utc=True); print("file sorted:",tt.is_monotonic_increasing,"dups",tt.duplicated().sum(),"rows>=cut",(tt>=CUT).sum())
D=Data(df); EV=evdays()
op=json.load(open("../orb.json")); print("op n",op["n"],op["first"],op["last"],op["nev"],op["meta"])
MONTHS=sorted(set(D.month)); NM=len(MONTHS); mix={m:i for i,m in enumerate(MONTHS)}
SUB=[("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")]
rng=np.random.default_rng(7)
BW=np.stack([np.bincount(rng.integers(0,NM,NM),minlength=NM) for _ in range(2000)]).astype(float)
def boot(m,x):
    s=np.bincount(m,x,NM); c=np.bincount(m,minlength=NM); den=BW@c; ok=den>0
    return np.percentile((BW@s)[ok]/den[ok],[2.5,97.5])
FLS=list(itertools.product([0,1],repeat=3))
mine={}; rows=[]
ALLT={}
for sname in SESS:
    I=dayinfo(D,sname,EV); sig=signals(D,sname,I)
    print(sname,"or_days",len(I),"signals",len(sig),"long",sum(x[3]==1 for x in sig))
    for mode in ("break","fade"):
        for ex in RR:
            T=trades(D,sname,I,sig,mode,ex); ALLT[(sname,mode,ex)]=(I,T)
            for fl in FLS:
                X=[x for x in T if passes(I[x["d"]],x["sb"],fl)]
                key=f"{sname}|{mode}|{ex}|{''.join(map(str,fl))}"
                R=np.array([x["R"] for x in X]); P=np.array([x["pips"] for x in X]); m=np.array([mix[x["month"]] for x in X])
                mo=np.array([x["month"] for x in X])
                sub=[P[(mo>=a)&(mo<=b)].mean() if ((mo>=a)&(mo<=b)).any() else np.nan for a,b in SUB]
                subR=[R[(mo>=a)&(mo<=b)].mean() if ((mo>=a)&(mo<=b)).any() else np.nan for a,b in SUB]
                mine[key]=dict(n=len(X),pips=P.mean(),R=R.mean(),win=(P>0).mean(),pci=boot(m,P),rci=boot(m,R),sub=sub,subR=subR,worst=R.min(),ntail=int((R<-1.2).sum()),same=sum(x["same"] for x in X),gap=sum(x["why"]=="GAP" for x in X))
                o_=op["cells"][key]
                rows.append((key,len(X),o_["n"],P.mean(),o_["pips"],R.mean(),o_["R"],(P>0).mean(),o_["win"],R.min(),o_["worst"]))
cmp=pd.DataFrame(rows,columns="key n n_op pips pips_op R R_op win win_op worst worst_op".split())
cmp["dn"]=cmp.n-cmp.n_op; cmp["dp"]=cmp.pips-cmp.pips_op; cmp["dR"]=cmp.R-cmp.R_op; cmp["dw"]=cmp.worst-cmp.worst_op
pd.set_option("display.width",250,"display.max_rows",200)
print("max |dn|",cmp.dn.abs().max(),"max|dp|",cmp.dp.abs().max(),"max|dR|",cmp.dR.abs().max(),"max|dworst|",cmp.dw.abs().max())
print(cmp[(cmp.dn!=0)|(cmp.dp.abs()>0.005)|(cmp.dR.abs()>0.0005)][["key","n","n_op","pips","pips_op","R","R_op"]].to_string())
# CI compare + counts
ab_p=ab_r=be_p=be_r=s3p=s3r=0; cidiff=0
for k,v in mine.items():
    o_=op["cells"][k]
    ab_p+=v["pci"][0]>0; be_p+=v["pci"][1]<0; ab_r+=v["rci"][0]>0; be_r+=v["rci"][1]<0
    s3p+=all(x>0 for x in v["sub"]); s3r+=all(x>0 for x in v["subR"])
    cidiff=max(cidiff,abs(v["pci"][0]-o_["pips_ci"][0]),abs(v["pci"][1]-o_["pips_ci"][1]))
print("counts mine: CI>0 R",ab_r,"pips",ab_p,"| CI<0 R",be_r,"pips",be_p,"| sub3 R",s3r,"pips",s3p,"| max CI diff pips",cidiff)
print("mean<0 cells:",sum(v["pips"]<0 for v in mine.values()),"of",len(mine))
import pickle; pickle.dump((mine,),open("mine.pkl","wb"))
for k in ["LDN|break|S1|010","LDN|break|S1|011","LDN|break|S2|011","NY|fade|S1|000","NY|fade|S2|010"]:
    v=mine[k]; print(k,{a:(np.round(b,3) if not isinstance(b,int) else b) for a,b in v.items()})
print("same-bar total/gap total by base:",{k:(sum(x["same"] for x in T),sum(x["why"]=="GAP" for x in T),len(T)) for k,(I,T) in ALLT.items()})
print(time.time()-T0)
