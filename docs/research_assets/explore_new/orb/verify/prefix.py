from v import *
full=load(); EV=evdays()
def build(df):
    D=Data(df); out={}
    for sname in SESS:
        I=dayinfo(D,sname,EV); sig=signals(D,sname,I)
        for mode in ("break","fade"):
            for ex in RR:
                for x in trades(D,sname,I,sig,mode,ex):
                    v=I[x["d"]]
                    out[(sname,mode,ex,x["d"])]=(str(D.t[x["e"]]),x["sb"],round(x["R"],9),round(x["pips"],6),str(D.t[x["x"]]),v["narrow"],v["pdir"],v["quiet"],round(v["hi"],6),round(v["lo"],6))
    return out
ref=build(full)
for cut in ["2024-06-12 09:00","2024-09-18 13:00","2025-01-15 10:00","2025-04-03 14:00","2025-06-02 00:00"]:
    c=pd.Timestamp(cut,tz="UTC"); sub=build(full[full.t_utc<c])
    # compare: every ref trade whose exit bar closes before the cut must exist identically; every sub trade with exit before cut too
    refc={k:v for k,v in ref.items() if pd.Timestamp(v[4])+pd.Timedelta(hours=1)<=c}
    subc={k:v for k,v in sub.items() if pd.Timestamp(v[4])+pd.Timedelta(hours=1)<=c}
    # signals (entry bar, side, filters) for any trade entered before cut, even if still open
    refs={k:(v[0],v[1])+v[5:] for k,v in ref.items() if pd.Timestamp(v[0])<c}
    subs={k:(v[0],v[1])+v[5:] for k,v in sub.items()}
    print(cut,"completed trades",len(refc),"identical:",refc==subc,"| signals",len(refs),"identical:",refs==subs)
# reverse direction: does adding post-cut bars change anything before the cut?
raw=load(None); allr=build(raw)
pre={k:v for k,v in allr.items() if k[3]<"2025-07-01"}
print("with later data appended, pre-cut trades identical:",pre==ref,len(pre),len(ref))
for cut in ["2024-09-18 13:00","2025-04-03 14:00"]:
    c=pd.Timestamp(cut,tz="UTC"); sub=build(full[full.t_utc<c])
    refc={k:v for k,v in ref.items() if pd.Timestamp(v[4])+pd.Timedelta(hours=1)<=c}
    bad=[(k,v,sub.get(k)) for k,v in refc.items() if sub.get(k)!=v]
    extra=[(k,v,ref[k]) for k,v in sub.items() if pd.Timestamp(v[4])+pd.Timedelta(hours=1)<=c and k not in refc]
    print(cut,"ref-completed trades differing in prefix:",len(bad),"| prefix trades cut short by end of data:",extra)
