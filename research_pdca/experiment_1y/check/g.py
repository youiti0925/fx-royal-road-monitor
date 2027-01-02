import sys, time
exec(open('e.py').read().split("for lad in ('H1>M5'")[0])
part=int(sys.argv[1])
jobs=[]
for n in ('H1>M5','M15>M5','big'):
    for r in entries(n).itertuples(): jobs.append((r.ladder,r.side,r.time,r.etype,r.entry,r.stop,r.target,r.opp))
jobs=jobs[part::2]; ok=0; bad=[]; t0=time.time(); done=0
for lad,side,t,et,en,st,tg,opp in jobs:
    if time.time()-t0>560: break
    m=m1[m1.t<t]
    d=lists(m,lad); d=mainf(d); done+=1
    x=d[(d.side==side)&(d.time==t)&(d.etype==et)]
    same_opp=d[(d.side==side)&(d.opp==str(opp))&(d.time<t)]
    if len(x) and abs(x.entry.values[0]-en)<1e-4 and abs(x.stop.values[0]-st)<1e-4 and abs(x.target.values[0]-tg)<1e-4 and not len(same_opp): ok+=1
    else: bad.append((lad,side,str(t),et,len(x),len(same_opp)))
print("part",part,"jobs",len(jobs),"checked",done,"identical",ok,"mismatch",len(bad),bad[:10])
