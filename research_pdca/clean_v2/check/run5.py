exec(open(__file__.replace("run5","run3")).read().split("def closed_dd")[0].split("# (2) truncation")[0])
full_V, full_K = base(D)
P=[]
for v,e0 in full_K:
    y=year(e0["T"]); bars=[]
    for u,up,trig in v["bars"]:
        if not up: continue
        e=levels(D,v,u)
        if e is None or year(e["T"])!=y: continue
        bars.append((trig,{X:(ev(e,X) or {}).get("pips") for X in ("X0","X1","X2")}, u - v["touch"]))
    P.append((y,bars))
rng=np.random.default_rng(1)
for y in (1,2):
    Q=[b for yy,b in P if yy==y]
    rate=np.mean([t for b in Q for t,_,_ in b])
    realoff=[next(o for t,_,o in b if t) for b in Q]
    print("y",y,"trigger rate %.2f"%rate,"median bars after touch: real %.0f uniform %.0f; median eligible bars per visit %.0f"%(np.median(realoff), np.median([o for b in Q for _,_,o in b]), np.median([len(b) for b in Q])))
    for X in ("X0","X1","X2"):
        val=lambda d: d[X] if d[X] is not None else 0.0
        real=sum(val(next(d for t,d,_ in b if t)) for b in Q)
        firstbar=sum(val(b[0][1]) for b in Q)
        A=np.array([np.array([val(d) for _,d,_ in b])[rng.integers(len(b),size=1000)] for b in Q]).sum(0)
        B=np.zeros(1000)
        for b in Q:
            a=np.array([val(d) for _,d,_ in b]); hit=rng.random((1000,len(b)))<rate
            B+=np.where(hit.any(1), a[hit.argmax(1)], 0)
        print("  %s real %.0f | first valid bar (no candle rule) %.0f | uniform bar mean %.0f p %.3f | random early bar, same trigger rate mean %.0f p %.3f"%(X,real,firstbar,A.mean(),(A>=real).mean(),B.mean(),(B>=real).mean()))
