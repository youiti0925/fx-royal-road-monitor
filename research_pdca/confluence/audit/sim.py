"""Auditor's own check, from the raw CSVs. Nothing imported from trackA/, trackB/ or review/. Development only.
usage: sim.py PAIR   -> out/PAIR.txt   (Track A sample + Track B rules B3 B5 B6)"""
import sys, gzip, json, bisect, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
P=sys.argv[1]; PAIRS=['USDJPY','EURUSD','GBPUSD','AUDUSD','EURJPY','GBPJPY','AUDJPY']; assert P in PAIRS
ROOT='/home/user/fx-royal-road-monitor/data/ohlc/'; CA='../trackA/out/cache/'; NY=ZoneInfo('America/New_York'); UTC=dt.timezone.utc
PIP=.01 if P[3:]=='JPY' else .0001; EPO=dt.datetime(1970,1,1); LOCK=int((dt.datetime(2024,1,1)-EPO).total_seconds()//60)
mins=lambda d:int((d-EPO).total_seconds()//60)
def nyoff(h,c={}):                       # NY offset in minutes at UTC epoch hour h
    if h not in c: c[h]=int(dt.datetime.fromtimestamp(h*3600,NY).utcoffset().total_seconds()//60)
    return c[h]
dc={}; bars={}; order=None
for y in range(2015,2024):
    d='fxcm_m1_old' if y<2022 else ('fxcm_m1_holdout' if P in('GBPJPY','AUDJPY') else 'fxcm_m1')
    with gzip.open(f'{ROOT}{d}/{P}_m1_{y}.csv.gz','rt') as f:
        hd=f.readline().strip().split(','); ix=[hd.index(k+s) for k in('Bid','Ask') for s in('Open','High','Low','Close')]
        for l in f:
            if int(l[6:10])>=2024: continue     # lock, before any price is parsed
            k=l[:10]
            if k not in dc: dc[k]=mins(dt.datetime(int(l[6:10]),int(l[:2]),int(l[3:5])))
            t=dc[k]+int(l[11:13])*60+int(l[14:16])
            if t in bars: continue
            q=l.rstrip().split(',')
            try: v=[float(q[i]) for i in ix]
            except ValueError: continue
            if any(x!=x for x in v): continue
            v=v[:4]+[max(a,b) for a,b in zip(v[4:],v[:4])]
            if any(v[s+1]<max(v[s],v[s+3])-1e-9 or v[s+2]>min(v[s],v[s+3])+1e-9 or v[s+2]<=0 for s in(0,4)): continue
            loc=t+nyoff(t//60)+420              # NY clock with 17:00 = midnight
            if (loc//1440+3)%7>4: continue
            bars[t]=(*v,loc)
T=sorted(bars); assert T[-1]<LOCK; V=[bars[t] for t in T]; del bars
print(P,'bars',len(T),'last',EPO+dt.timedelta(minutes=T[-1]))
# daily bars
DD={}
for v in V:
    k=v[8]//1440; b=DD.get(k)
    if b is None: DD[k]=[v[1],v[2],v[3],(v[3]+v[7])/2,1]
    else: b[0]=max(b[0],v[1]); b[1]=min(b[1],v[2]); b[2]=v[3]; b[3]=(v[3]+v[7])/2; b[4]+=1
K=sorted(k for k in DD if DD[k][4]>=720); H,L,C_,MC=[[DD[k][i] for k in K] for i in range(4)]
ATR=[]; a=None
for i in range(len(K)):
    tr=H[i]-L[i] if i==0 else max(H[i],C_[i-1])-min(L[i],C_[i-1]); a=tr if a is None else a+(tr-a)/14; ATR.append(a)
# ---------- Track A ----------
def trade(t,side,tg,late=0):
    loc=t+nyoff(t//60)+420; i=bisect.bisect_left(K,loc//1440)-1; U=.25*ATR[i]
    j=bisect.bisect_left(T,t+1+late); assert T[j]<=t+5+late
    e=V[j][4] if side>0 else V[j][0]; day=t//1440*1440
    end=min(T[j]+480,next(day+m for m in(20*60+30,21*60+30) if (day+m+nyoff((day+m)//60))%1440==990)); s=0 if side>0 else 4
    while True:
        if T[j]>=end:
            if T[j]-end<=60: return side*(V[j][s]-e)/PIP,U/PIP,T[j],'time'
            return side*(V[j-1][s+3]-e)/PIP,U/PIP,T[j-1],'gap'
        o,h,l=V[j][s:s+3]
        if (l<=e-U) if side>0 else (h>=e+U): return side*((min(e-U,o) if side>0 else max(e+U,o))-e)/PIP,U/PIP,T[j],'stop'
        if (h>=e+tg*U) if side>0 else (l<=e-tg*U): return tg*U/PIP,U/PIP,T[j],'target'
        j+=1
M=np.load(CA+'meta.npz'); mt,mp,ms,mx,mg,mu=(M[k] for k in('t','pair','side','exit','pips','U')); me=PAIRS.index(P); rng=np.random.default_rng(4242)
def chk(name,ids,q,tg):
    n=bad=0; g=[]; w=0
    for r in ids:
        a,u,x,_=trade(int(mt[r]),int(ms[r]),tg); n+=1; ok=abs(a-mg[r,q])<.01 and abs(u-mu[r])<.01 and x==mx[r,q]; bad+=not ok; g.append(a-.3)
        if not ok: print('   diff',name,r,a,mg[r,q],u,mu[r],x,mx[r,q])
    print('A',name,'checked',n,'different',bad,'sum_net %.3f'%sum(g),'wins',sum(x>0 for x in g),'sumwin %.3f'%sum(x for x in g if x>0))
for c,q,tg in(('GBM_S10',0,1.),('GBM_S15',1,1.5),('LOG_S10',0,1.)):
    z=np.load(CA+f'pred/{c}_real.npz')['traded']; z=z[mp[z]==me]; chk(c+' traded(all)',z,q,tg)
z=np.load(CA+'pred/GBM_S07_real.npz'); r7=z['rows']; m=(z['p']>=.60)&(mp[r7]==me); chk('S07 rows with p>=60 (random 300)',rng.choice(r7[m],300,replace=False),2,.7)
# ---------- Track B ----------
n=len(K); W=[None]*n; e=None; num=den=0.; dec=.5**(1/33); R=[0]+[np.log(MC[i]/MC[i-1]) for i in range(1,n)]
for i in range(1,n):
    num=num*dec+R[i]**2; den=den*dec+1
    if i>=60: W[i]=min(3,.005/np.sqrt(num/den))
def wild(x,m):
    o=[]; a=None
    for v in x: a=v if a is None else a+(v-a)/m; o.append(a)
    return o
up,dn=wild([0]+[max(C_[i]-C_[i-1],0) for i in range(1,n)],3),wild([0]+[max(C_[i-1]-C_[i],0) for i in range(1,n)],3)
RSI=[100*u/(u+d) if u+d else 50 for u,d in zip(up,dn)]
# pandas true-range starts one bar later; irrelevant after ~200 bars
Lc=[v[8] for v in V]
def swing(rule):
    pos=0; w=0.; stop=None; seen=0; held=0; rec=[]; ent=None
    def scan(j):
        nonlocal pos,w,stop,seen
        for i in range(seen,j) if stop is not None and pos else ():
            v=V[i]
            if (v[2]<=stop) if pos>0 else (v[5]>=stop):
                rec.append((*ent,i,min(stop,v[0]) if pos>0 else max(stop,v[4]))); pos=0; w=0.; stop=None; seen=i; return True
        seen=max(seen,j); return False
    for k in range(n):
        d=K[k]; j=bisect.bisect_left(Lc,(d+1)*1440); scan(j)
        if W[k] is None: continue
        c=C_[k]; new=pos; sd=None
        if rule=='B5':
            if k<99: continue
            m=sum(C_[k-99:k+1])/100
            if pos:
                held+=1
                if (RSI[k]>=50 if pos>0 else RSI[k]<=50) or held>=10: new=0
            else:
                if c>m and RSI[k]<20: new,held,sd=1,0,2.5*ATR[k]
                elif c<m and RSI[k]>80: new,held,sd=-1,0,2.5*ATR[k]
        elif rule=='B3':
            if c>max(H[k-20:k]): new=1
            elif c<min(L[k-20:k]): new=-1
            elif pos>0 and c<min(L[k-10:k]): new=0
            elif pos<0 and c>max(H[k-10:k]): new=0
        else:
            x=[MC[i]/MC[i-1]-1 for i in range(k-59,k+1)]; s=np.std(x,ddof=1)*5**.5; r=MC[k]/MC[k-5]-1
            if abs(r)>1.5*s: new=-1 if r>0 else 1; held=0
            elif pos:
                held+=1
                if held>=3: new=0
        nd=d+(3 if (d+3)%7==4 else 1); j=bisect.bisect_left(Lc,nd*1440+180)
        if j>=len(V): break
        if scan(j) and new: continue_same=True
        else: continue_same=False
        if continue_same or new==pos: continue
        v=V[j]; px=v[4] if new>pos else v[0]
        if pos: rec.append((*ent,j,px))
        pos=new; stop=None
        if pos:
            ent=(pos,j,px); seen=j
            if sd: stop=px-pos*sd
    return rec
Q=pd.read_csv('../trackB/results/positions.csv.gz'); Q=Q[(Q.pair==P)&Q.closed&Q.exit_year.between(2018,2023)]
for rule in('B3','B5','B6'):
    mine=[(s,Lc[i],a,Lc[j],b) for s,i,a,j,b in swing(rule) if 2018<=(EPO+dt.timedelta(minutes=Lc[j])).year<=2023]
    th=Q[Q.rule==rule]; key={(int(s),str(EPO+dt.timedelta(minutes=l))[:16]):(a,str(EPO+dt.timedelta(minutes=x))[:10],b) for s,l,a,x,b in mine}
    ok=0
    for q in th.itertuples():
        m=key.get((q.side,q.entry_min_utc[:16].replace('T',' '))); ok+=m is not None and abs(m[0]-q.entry_px)<1e-6 and abs(m[2]-q.exit_px)<1e-6 and m[1]==q.exit_date
    g=[s*(b-a)/PIP-.3 for s,_,a,_,b in mine]
    print('B',rule,'mine',len(mine),'theirs',len(th),'same entry/exit time and price',ok,'gross-0.3 pips sum %.1f wins %d'%(sum(g),sum(x>0 for x in g)))
