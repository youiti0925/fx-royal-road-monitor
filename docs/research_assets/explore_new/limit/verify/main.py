import sys; sys.dont_write_bytecode=True
from v import *
t0=time.time()
df=load(); d=prep(df)
print("rows",len(df),df.t.min(),df.t.max(),"elig",d["elig"].sum())
op=json.load(open("../res.json"))["res"]
# control pools
POOL={}
for name,T,S in EXITS:
    for slip in (0,1):
        for s in (1,-1):
            for e in np.flatnonzero(d["elig"]):
                px=d["o"][e]+d["sp"][e]+slip*0.2*PIP if s==1 else d["o"][e]-slip*0.2*PIP
                r=simulate(d,int(e),s,px,T,S,False)
                if r: POOL.setdefault((name,slip,s,int(d["hour"][e])),[]).append(r[0])
POOL={k:np.array(v) for k,v in POOL.items()}
for name,_,_ in EXITS:
    for slip in (0,1): print("baseline",name,slip,np.concatenate([v for k,v in POOL.items() if k[0]==name and k[1]==slip]).mean())
out={}
rng=np.random.default_rng(7)
for lv in LEVELS:
  for name,T,S in EXITS:
    for fv in FILLS:
        tr=run(d,lv,fv,T,S); st=stats(d,tr,S,rng)
        grp={}
        for t in tr: grp[(t["s"],int(d["hour"][t["e"]]))]=grp.get((t["s"],int(d["hour"][t["e"]])),0)+1
        sP=np.zeros(1000)
        for (s,hh),cn in grp.items():
            pool=POOL[(name,1 if fv=="MARKET" else 0,s,hh)]; sP+=pool[rng.integers(0,len(pool),(1000,cn))].sum(1)
        sP/=len(tr); st["ctl"]=sP.mean(); st["pct"]=(sP<st["pips"]).mean()*100
        th=[t["pips"] for t in tr if t["thru"]]; to=[t["pips"] for t in tr if not t["thru"]]
        st["thru"]=(len(th),np.mean(th) if th else None); st["touch"]=(len(to),np.mean(to) if to else None)
        if fv!="MARKET":
            tu=run(d,lv,fv,T,S,upper=True); su=stats(d,tu,S,rng); st["upper"]=(su["n"],su["pips"],su["ci"],su["sub"])
        out[f"{lv}|{name}|{fv}"]=st
        o_=op[f"{lv}|{name}|{fv}"]
        print(f"{lv:5s} {name} {fv:6s} n={st['n']:4d}/{o_['n']:4d} win={st['win']:.3f}/{o_['win']:.3f} pips={st['pips']:+.2f}/{o_['pips']:+.2f} ci=[{st['ci'][0]:+.2f},{st['ci'][1]:+.2f}]/[{o_['pips_ci'][0]:+.2f},{o_['pips_ci'][1]:+.2f}] sub="+" ".join(f"{x:+.2f}" for x in st['sub'])+" / "+" ".join(f"{x['pips']:+.2f}" for x in o_['sub'].values())+f" pct={st['pct']:.0f}/{o_['ctl']['pct']:.0f} ctl={st['ctl']:+.2f}/{o_['ctl']['pips']:+.2f} tail={st['tail']}/{o_['ntail']} worst={st['worst']:.2f}/{o_['worst']:.2f} dd={st['dd']:.1f}/{o_['dd']:.1f}"+(f" UP n={st['upper'][0]} {st['upper'][1]:+.2f}/{o_['upper']['pips']:+.2f} ci=[{st['upper'][2][0]:+.2f},{st['upper'][2][1]:+.2f}] sub="+" ".join(f"{x:+.2f}" for x in st['upper'][3]) if fv!='MARKET' else ""))
json.dump(out,open("mine.json","w"),default=float,indent=1)
print(time.time()-t0)
