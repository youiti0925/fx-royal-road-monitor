"""Independent recomputation of Track B (8 rules, B-ALL) from raw data. No code shared with trackB."""
import numpy as np, pandas as pd, rawload as RL
RT=pd.read_csv('../trackB/rates.csv').set_index('year'); DAY=pd.Timedelta(days=1); H=pd.Timedelta(hours=1)
raw={p:RL.load(p) for p in RL.P}
raw={p:r[r.k<'2024-01-01'] for p,r in raw.items()}
cal=pd.bdate_range(min(r.k.iloc[0] for r in raw.values()).normalize(),'2023-12-29')
def ew(x,n): return pd.Series(x).ewm(alpha=1/n,adjust=False,min_periods=n).mean()
def bars(r,f,m):
    g=r.groupby(r.k.dt.floor(f).values); b=pd.DataFrame(dict(h=g.bh.max(),l=g.bl.min(),c=g.bc.last(),mc=(g.bc.last()+g.ac.last())/2,n=g.size())); return b[b.n>=m]
def tr(b): p=b.c.shift(); return pd.concat([b.h-b.l,(b.h-p).abs(),(b.l-p).abs()],axis=1).max(axis=1)
D={};F={}
for p,r in raw.items():
    d=bars(r,'D',720); x=np.log(d.mc).diff(); d['sg']=np.sqrt((x**2).ewm(halflife=33,min_periods=60).mean()); d['w']=np.minimum(3,.005/d.sg)
    d['atr']=ew(tr(d),14); u=d.c.diff().fillna(0); a,b=ew(u.clip(lower=0),3),ew((-u).clip(lower=0),3); d['rsi']=100*a/(a+b)
    d['s100']=d.c.rolling(100).mean(); d['s50']=d.c.rolling(50).mean(); D[p]=d
CC=['USD','EUR','GBP','AUD','JPY']; Z={p:(np.log(d.mc).diff(63)/(d.sg*63**.5)) for p,d in D.items()}
Zd=pd.DataFrame(Z).ffill(); st=pd.DataFrame({c:sum((Zd[p]*(1 if p[:3]==c else -1) for p in RL.P if c in p))/sum(c in p for p in RL.P) for c in CC}); rk=st.rank(axis=1,method='first')
rk[st.isna().any(axis=1)]=np.nan
def nxt(d): return d+DAY*(3 if d.day_of_week==4 else 1)
class Sim:
    def __init__(s,p):
        r=raw[p]; s.k=r.k.values; s.a={c:r[c].values for c in ('bo','bl','ao','ah')}; s.w=0.; s.stop=None; s.at=0; s.f=[]
    def i(s,T): return int(np.searchsorted(s.k,np.datetime64(T)))
    def run(s,j):                       # look for the stop up to bar j
        i,s.at=s.at,max(s.at,j)
        if s.stop is None or s.w==0 or j<=i: return False
        L=s.w>0; hit=np.flatnonzero(s.a['bl'][i:j]<=s.stop) if L else np.flatnonzero(s.a['ah'][i:j]>=s.stop)
        if not len(hit): return False
        n=i+hit[0]; hs=(s.a['ao'][n]-s.a['bo'][n])/2; px=min(s.stop,s.a['bo'][n]) if L else max(s.stop,s.a['ao'][n])
        s.f.append((n,0.,px,px)); s.w=0.; s.stop=None; return True
    def go(s,j,w):
        if j>=len(s.k): return False
        if np.sign(w)==np.sign(s.w) and (w==0 or abs(w-s.w)<=.2*abs(s.w)): return False
        s.f.append((j,w,s.a['ao'][j] if w>s.w else s.a['bo'][j],(s.a['ao'][j]+s.a['bo'][j])/2)); s.w=w
        if w==0: s.stop=None
        return True
def daily(p,rule):
    s=Sim(p); d=D[p]; c=d.c.values; hold=0
    n1,n2={'B3':(20,10),'B4':(55,20)}.get(rule,(20,10)); hi=d.h.shift().rolling(n1).max().values; lo=d.l.shift().rolling(n1).min().values; xh=d.h.shift().rolling(n2).max().values; xl=d.l.shift().rolling(n2).min().values
    r5=(d.mc/d.mc.shift(5)-1).values; sd=(d.mc.pct_change().rolling(60).std()*5**.5).values
    for i,(day,w) in enumerate(zip(d.index,d.w.values)):
        s.run(s.i(day+DAY))
        if not np.isfinite(w): continue
        o=np.sign(s.w); sg=o; sl=None
        if rule in('B3','B4'):
            if np.isnan(hi[i]): continue
            if c[i]>hi[i]: sg=1
            elif c[i]<lo[i]: sg=-1
            elif (o>0 and c[i]<xl[i]) or (o<0 and c[i]>xh[i]): sg=0
        elif rule=='B6':
            if np.isnan(sd[i]): continue
            if abs(r5[i])>1.5*sd[i]: sg=-np.sign(r5[i]); hold=0
            elif o: hold+=1; sg=0 if hold>=3 else o
        else:
            q,m=d.rsi.values[i],d.s100.values[i]
            if np.isnan(m): continue
            if o: hold+=1; sg=0 if o*(q-50)>=0 or hold>=10 else o
            elif (c[i]>m and q<20) or (c[i]<m and q>80): sg=1 if c[i]>m else -1; hold=0; sl=2.5*d.atr.values[i]
        j=s.i(nxt(day)+3*H); was=np.sign(s.w)
        if s.run(j) and sg==was: continue
        old=np.sign(s.w)
        if s.go(j,sg*w) and sl and sg!=old: s.stop=s.f[-1][2]-sg*sl; s.at=j
    s.run(len(s.k)); return s
def weekly(p,rule):
    s=Sim(p); d=D[p]; m=d.mc.values; base,q=p[:3],p[3:]
    for f in pd.date_range(d.index[0],'2023-12-31',freq='W-FRI'):
        i=d.index.searchsorted(f,'right')-1
        if i<0 or np.isnan(d.w.iloc[i]): continue
        if rule=='B7':
            z=rk.loc[d.index[i]]; v=(z[base]-z[q])/4
            if np.isnan(v): continue
        else:
            n=63 if rule=='B1' else 252
            if i<n: continue
            v=np.sign(m[i]-m[i-n])
        s.go(s.i(nxt(f)+3*H),v*d.w.iloc[i])
    return s
def h4(p):
    s=Sim(p); h=bars(raw[p],'4h',120); d=D[p]; A=ew(tr(h),14).values; hi=h.h.shift().rolling(30).max().values; lo=h.l.shift().rolling(30).min().values; best=0
    ends=d.index+DAY
    for i,(k,c) in enumerate(zip(h.index,h.c.values)):
        T=k+4*H; s.run(s.i(T)); j=ends.searchsorted(T,'right')-1
        if j<0 or np.isnan(d.w.iloc[j]) or np.isnan(d.s50.iloc[j]) or np.isnan(hi[i]): continue
        up=np.sign(d.c.iloc[j]-d.s50.iloc[j]); sg=1 if c>hi[i] and up>0 else -1 if c<lo[i] and up<0 else 0
        o=np.sign(s.w); x=sg or o
        e=s.i(nxt(T.normalize()-DAY)+3*H if T==T.normalize() else T+pd.Timedelta(minutes=5))
        if o and x==o:
            best=max(best,c) if o>0 else min(best,c); l=best-o*3*A[i]; s.stop=max(s.stop,l) if o>0 else min(s.stop,l)
        if s.run(e) and x==o: continue
        old=np.sign(s.w)
        if x and s.go(e,x*d.w.iloc[j]) and x!=old: best=c; s.stop=c-x*3*A[i]; s.at=e
    s.run(len(s.k)); return s
def pnl(p,s,c):
    r=raw[p]; pip=.01 if 'JPY' in p else .0001; n=len(cal); mk=((r.bc+r.ac)/2).groupby(r.k.dt.floor('D').values).last().reindex(cal).ffill().values
    f=pd.DataFrame(s.f,columns=['i','w','px','mid']); f['row']=cal.searchsorted(pd.DatetimeIndex(s.k[f.i.values]).normalize()); f['q']=f.w/f.mid; f['dq']=f.q.diff().fillna(f.q)
    cash=np.bincount(f.row,weights=-f.dq*f.px-f.dq.abs()*pip*c/2,minlength=n); q=pd.Series(f.q.values,index=f.row).groupby(level=0).last().reindex(range(n)).ffill().fillna(0).values
    val=np.cumsum(cash)+q*np.nan_to_num(mk); g=np.diff(val,prepend=0); nt=np.r_[0,np.diff(cal.values)/np.timedelta64(1,'D')]
    N=np.r_[0,(q*np.nan_to_num(mk))[:-1]]; yr=np.r_[cal.year[0],cal.year[:-1]]; rd=(RT.loc[yr,p[:3]].values-RT.loc[yr,p[3:]].values)/100
    closed=int(((f.w==0)|((np.sign(f.w)*np.sign(f.w.shift()).fillna(0))<0)).loc[lambda z:z.values].index.map(lambda a:np.sign(f.w.shift().fillna(0).loc[a])!=0 and cal.year[f.row.loc[a]]>=2018).to_numpy(dtype=bool).sum()) if len(f) else 0
    return g+N*rd*nt/365-abs(N)*.01*nt/365, closed
RU=['B1','B2','B3','B4','B5','B6','B7','B8']; S={(u,p):(weekly(p,u) if u in('B1','B2','B7') else h4(p) if u=='B8' else daily(p,u)) for u in RU for p in RL.P}
ref=pd.read_csv('../trackB/results/daily.csv.gz',parse_dates=['date']).set_index('date'); assert (ref.index==cal).all()
ev=cal.year>=2018; pos=pd.read_csv('../trackB/results/positions.csv.gz'); NEED=dict(zip(RU,[64,253,61,61,101,66,64,61]))
def nw(x):
    w=pd.Series(x,index=cal)[ev].resample('W').sum().values; w=w[:]; e=w-w.mean(); v=e@e/len(w)
    for l in range(1,5): v+=2*(1-l/5)*(e[l:]@e[:-l])/len(w)
    return w.mean()/np.sqrt(v/len(w))
for c in (.3,.8):
    R={}
    for u in RU:
        z=[pnl(p,S[u,p],c) for p in RL.P]; R[u]=np.mean([a for a,_ in z],0)
        if c==.3:
            m=pos[(pos.rule==u)&pos.closed&(pos.exit_year>=2018)]; print(u,f'mine {100*R[u][ev].sum():+.2f}% theirs {100*ref[u+"_0.3"][ev].sum():+.2f}% max daily diff {abs(R[u]-ref[u+"_0.3"].values).max():.1e} closed mine {sum(k for _,k in z)} theirs {len(m)}')
    R=pd.DataFrame(R,index=cal); sc=(.1/(R.rolling(252).std().shift()*252**.5)).clip(upper=3)
    for u in RU:
        first=max(cal.searchsorted(D[p].index[NEED[u]])+1 for p in RL.P); sc.iloc[:first+252,sc.columns.get_loc(u)]=np.nan
    B=(sc*R).mean(axis=1).fillna(0); print(f'B-ALL cost {c}: mine {100*B[ev].sum():+.2f}% theirs {100*ref[f"ball_{c}_base"][ev].sum():+.2f}%  weekly t {nw(B.values):+.2f}  years',{int(y):round(100*v,2) for y,v in B[ev].groupby(cal[ev].year).sum().items()})
