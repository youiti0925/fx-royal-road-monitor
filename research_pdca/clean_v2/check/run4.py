exec(open(__file__.replace("run4","run3")).read().split("def closed_dd")[0].split("# (2) truncation")[0])
full_V, full_K = base(D)
for same_bar, first_only in ((0,0),(1,0),(0,1),(1,1)):
    R=[]
    for v,e0 in full_K:
        y=year(e0["T"]); last=None; n=0
        for u,up,trig in v["bars"]:
            if not (up and trig): continue
            e=levels(D,v,u)
            if e is None or year(e["T"])!=y: continue
            t=ev(e,"X0") if e["x0"] else None
            if t is None:
                if first_only and n==0 and e["u"]==e0["u"]: break
                continue
            if last is not None and not (t["T"]>=last if same_bar else t["T"]>last): continue
            t["year"]=y; R.append(t); last=D.t[t["K"]]; n+=1
            if n==3: break
    for y in (1,2):
        z=sorted([t for t in R if t["year"]==y],key=lambda t:t["K"]); p=np.array([t["pips"] for t in z]); eq=np.r_[0,p.cumsum()]
        print("allow close at exit-minute",same_bar,"stop if first has no X0",first_only,"y",y,len(p),round(p.sum()),"worst",round(p.min()),"dd",round((np.maximum.accumulate(eq)-eq).max()))
