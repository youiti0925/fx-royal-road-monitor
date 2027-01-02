import runpy, collections, datetime as dt
from types import SimpleNamespace as NS
import numpy as np
from common import *
g=runpy.run_path('part_b.py') if False else None
src=open('part_b.py').read().split("TR={(kd")[0]
exec(src)
from fx_monitor.research import sim as S
from fx_monitor.research.exits import ExitSpec
specs={"X20":ExitSpec("X20","PIPS",20,"PIPS",20,None,"COMPUTED",""),"X30":ExitSpec("X30","PIPS",30,"PIPS",30,None,"COMPUTED",""),
       "XS1":ExitSpec("XS1","TRIGGER",None,"RR",1,None,"COMPUTED",""),"XS2":ExitSpec("XS2","TRIGGER",None,"RR",2,None,"COMPUTED","")}
rng=np.random.default_rng(1); keys=[k for k,v in CACHE.items() if v]
tot=0;bad=collections.Counter()
for j in rng.choice(len(keys),6000,replace=False):
    k,s,ex=keys[j]; e=k+1
    stop=(min(l[k],l[k-1])-0.5*a[k]) if s==1 else (max(h[k],h[k-1])+0.5*a[k])
    tr=NS(id="x",t_close_k=int(tc[k]),side="LONG" if s==1 else "SHORT",stop=float(stop),atr_pips=float(a[k]/PIP),timeout_t=int(tc[min(e+47,n-1)]),tf="H1")
    r=S.simulate(b,tr,specs[ex],COST_AUTO,PIP)
    if r.r is None: bad["repo_"+r.outcome+r.reason]+=1; continue
    tot+=1
    if abs(r.r-CACHE[(k,s,ex)][0])>1e-6: bad["diff_repo_"+r.outcome+r.reason+"_mine_"+CACHE[(k,s,ex)][5]]+=1
print("compared",tot,dict(bad))
gaps=[(dt.datetime.fromtimestamp(int(b.t[i-1]),dt.timezone.utc), dt.datetime.fromtimestamp(int(b.t[i]),dt.timezone.utc), round((o[i]-c[i-1])/PIP,1)) for i in range(1,n) if abs(o[i]-c[i-1])/PIP>8]
for x in gaps: print(x[0].strftime("%Y-%m-%d %a %H:%M"), x[1].strftime("%a %H:%M"), x[2])
import json
R=json.load(open('part_b.json'))
for sec in ('main','counter','every'):
    V={k:v for k,v in R[sec].items() if v['n']>0}
    print(sec,len(R[sec]),len(V),'win>be',sum(v['win']>v['be'] for v in V.values()),'R>0',sum(v['R']>0 for v in V.values()),
      'ciLo>0',[k for k,v in V.items() if v['R_ci'][0]>0],'ciHi<0',sum(v['R_ci'][1]<0 for v in V.values()),
      'allsub>0',[k for k,v in V.items() if all(s['n'] and s['R']>0 for s in v['sub'].values())],
      'allsub>0 n>=30', sum(all(s['n'] and s['R']>0 for s in v['sub'].values()) and v['n']>=30 for v in V.values()))
    for p in ('P1','P2','P3'): print(p,sum((v['sub'][p]['n']>0 and v['sub'][p]['R']>0) for v in V.values()))
x=R['rand']; print('pct>=.95',[k for k,v in x.items() if v['pct']>=.95],'pct<=.05',[k for k,v in x.items() if v['pct']<=.05])
print('F1/F2 main R> counter R', sum(R['main'][k]['R']>v['R'] for k,v in R['counter'].items() if v['n']), sum(v['n']>0 for v in R['counter'].values()))
tails={}
for k,v in R['main'].items():
    for t in v.get('tail',[]): tails[(t[0],t[1],t[2],t[3],t[4])]=1
print('uniq main tail',len(tails), sorted(collections.Counter(t[1][:10] for t in tails).items()), min(t[3] for t in tails), collections.Counter(t[4] for t in tails))
