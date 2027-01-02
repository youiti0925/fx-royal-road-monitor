"""別の点検役の自前コード。作り手の zoom.py は読み込まない(表の行と1分足だけを使う)。判断の足より後は使わない。"""
from bisect import bisect_left
import sys; sys.dont_write_bytecode=True
import numpy as np, pandas as pd
from pathlib import Path
R=Path('/home/user/fx-royal-road-monitor'); T=R/'research_pdca/deck_draft/zoom/tables'; O=Path(__file__).parent
A0,A1=pd.Timestamp('2022-01-01'),pd.Timestamp('2025-07-01')
f=[]
for y in range(2022,2026):
    d=pd.read_csv(R/f'data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz'); d['t']=pd.to_datetime(d.DateTime,format='%m/%d/%Y %H:%M:%S.%f'); f.append(d[(d.t>=A0)&(d.t<A1)][['t','BidOpen','BidHigh','BidLow','BidClose']])
m=pd.concat(f).sort_values('t'); m.columns=list('tohlc'); m=m.set_index('t')
def bars(tf):
    if tf=='H4':
        loc=(m.index.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)+pd.Timedelta('7h')).floor('4h'); end=None
        g=m.groupby(loc).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'))
        fx=lambda x:(pd.DatetimeIndex(x)-pd.Timedelta('7h')).tz_localize('America/New_York',ambiguous=True,nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
        e=fx(g.index+pd.Timedelta('4h')); g.index=fx(g.index); g['end']=e
    else:
        w={'M1':'1min','M5':'5min','M15':'15min','H1':'1h'}[tf]
        g=m.resample(w).agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); g['end']=g.index+pd.Timedelta(w)
    pc=g.c.shift().fillna(g.c); tr=np.maximum(g.h,pc)-np.minimum(g.l,pc); g['a']=tr.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    return g
def dow(g,k=5):
    """M166 を自分で書いた物: 上向きの間、その上げの最高値より前の最後の谷を終値で割ったら下向き。"""
    h,l,c=g.h.values,g.l.values,g.c.values; n=len(c); s=np.zeros(n,int); st=0; hi=[];lo=[]; peak=None
    for i in range(n):
        q=i-k
        if q>=k:
            if h[q]>h[q-k:q].max() and h[q]>=h[q+1:i+1].max(): hi.append(q)
            if l[q]<l[q-k:q].min() and l[q]<=l[q+1:i+1].min(): lo.append(q)
        if st==0:
            if hi and c[i]>h[hi[-1]]: st,peak=1,i
            elif lo and c[i]<l[lo[-1]]: st,peak=-1,i
        elif st==1:
            if h[i]>h[peak]: peak=i
            b=bisect_left(lo,peak)
            if b and c[i]<l[lo[b-1]]: st=-1; peak=peak+int(np.argmin(l[peak:i+1]))
        else:
            if l[i]<l[peak]: peak=i
            b=bisect_left(hi,peak)
            if b and c[i]>h[hi[b-1]]: st=1; peak=peak+int(np.argmax(h[peak:i+1]))
        s[i]=st
    return s
B={};D={}
def get(tf):
    if tf not in B:B[tf]=bars(tf)
    return B[tf]
mt=m.index.values; mh,ml=m.h.values,m.l.values
def run(name):
    d=pd.read_csv(T/name); bad=[]
    for r in d.itertuples():
        H,L=r.ladder.split('>'); g=get(L); s=1 if r.side=='long' else -1
        if L not in D: D[L]={k:g[k].values for k in ['o','h','l','c','a','end']}|{'t':g.index.values}
        x=D[L]; 
        o,c=s*x['o'],s*x['c']
        up,lw=(x['h'],x['l']) if s>0 else (-x['l'],-x['h'])
        i,t=int(r.i),int(r.break_i); a=x['a']; v=[]
        if x['end'][i]!=np.datetime64(r.time) or abs(x['c'][i]-r.entry)>1e-6: v.append('time_price')
        P={k[2:]:int(getattr(r,k)) for k in r._fields if k.startswith('p_') and getattr(r,k)==getattr(r,k)}
        if r.pattern=='DB': ln=lambda j:up[P['N']]
        else:
            q=P.get('N2') if r.pattern=='IHS' else P['N']; p=P['N'] if r.pattern=='IHS' else P['A']
            ln=lambda j:up[p]+(up[q]-up[p])*(j-p)/(q-p)
        if not(c[t]>ln(t)+.3*a[t] and c[t-1]<=ln(t-1)+.3*a[t-1]): v.append('no_cross')
        if r.etype==1 and not(i==t+1 and c[i]>c[t] and c[i]>o[i]): v.append('next_bar')
        if r.etype==1 and not c[i]>ln(i): v.append('entry_back_inside')
        if r.etype==2 and not(c[i]>ln(i) and lw[i]<=ln(i)+.3*a[i] and i>t+1): v.append('return')
        A,Rr=P['A'],P['R']
        if r.pattern=='IHS':
            hd=P['Hd']; 
            if not(A<P['N']<hd<P['N2']<Rr<t): v.append('order')
            if lw[A:i+1].min()<lw[hd]: v.append('pattern_broken')
            if min(lw[A],lw[Rr])-lw[hd]<=0: v.append('head')
            sr=lw[Rr]
            if lw[Rr:i+1].min()<lw[Rr]: v.append('shoulder_broken')
        elif r.pattern=='DB':
            sr=min(lw[A],lw[Rr])
            if not A<P['N']<Rr<t or lw[A:i+1].min()<sr: v.append('pattern_broken')
            if abs(lw[A]-lw[Rr])>.5*a[Rr]+1e-9: v.append('db_tol')
        else: sr=None
        if sr is not None and abs(s*r.stop-(sr-.5*a[i]))>2e-5: v.append('stop_place')
        y0,y1=np.searchsorted(mt,[x['end'][Rr],x['end'][i]])
        z=ml[y0:y1].min() if s>0 else -mh[y0:y1].max()
        if z<=s*r.stop: v.append('stop_traded')
        top=int(r.top_i)
        if lw[top+1:i+1].min()<lw[int(r.low_i)] : v.append('new_low_after')
        if up[top+1:i+1].max()>up[top]: v.append('pullback_over')
        if c[i]>up[top]: v.append('entry_above_top')
        hg=get(H)
        if H+'d' not in D: D[H+'d']=dow(hg)
        j=np.searchsorted(hg.end.values,x['end'][i],side='right')-1
        if D[H+'d'][j]!=s: v.append('direction')
        bad.append('|'.join(v))
    d['bad']=bad
    print('==',name,len(d)); print(d.bad.value_counts().to_string())
    # 重なり
    phys=d.drop_duplicates(['side','time']); print('同じ向き・同じ時刻を1つに',len(phys))
    for gate,q in (('全部',d),('A',d[d.rr_height>=2]),('B',d[d.rr_near>=2]),('AかB',d[(d.rr_height>=2)|(d.rr_near>=2)]),('直近の端',d[d.rr_top>=2])):
        p=q.drop_duplicates(['side','time'])
        # 機会: 同じ底、または同じ入りの時刻でつながる物を1つに
        par={}
        def fd(z):
            par.setdefault(z,z)
            while par[z]!=z:z=par[z]
            return z
        for r in q.itertuples():
            par[fd(('o',r.side,r.opp))]=fd(('t',r.side,r.time))
        n2=len({fd(('o',r.side,r.opp)) for r in q.itertuples()})
        nk=q.drop_duplicates(['side','opp']).shape[0]
        print(gate,'行',len(q),'重なりなしの入り',len(p),'機会',nk,'機会(時刻でもつなぐ)',n2,'/日 %.3f %.3f /週 %.2f %.2f'%(len(p)/873,n2/873,len(p)/873*5,n2/873*5),'①',(p.etype==1).sum(),'②',(p.etype==2).sum())
    d.to_csv('/tmp/claude-0/s/297670254253/scratchpad/chk_'+name,index=False)
    return d
if __name__=='__main__':
    for n in sys.argv[1:]: run(n)
