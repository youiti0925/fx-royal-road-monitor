"""独立の作り直し(点検用)。成績は計算しない。判断の足より後は見ない。"""
import sys; sys.dont_write_bytecode=True
import numpy as np, pandas as pd
from pathlib import Path
R=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
A0,Z0=pd.Timestamp('2022-01-01'),pd.Timestamp('2025-07-01')
def load():
    out=[]
    for y in (2022,2023,2024,2025):
        d=pd.read_csv(R/f'data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz',usecols=['DateTime','BidOpen','BidHigh','BidLow','BidClose','AskClose'])
        d['t']=pd.to_datetime(d.DateTime,format='%m/%d/%Y %H:%M:%S.%f'); out.append(d[(d.t>=A0)&(d.t<Z0)])
    d=pd.concat(out).sort_values('t'); d.columns=['dt','o','h','l','c','ac','t']
    return d[['t','o','h','l','c','ac']].reset_index(drop=True)
class B: pass
def frame(m,tf):
    if tf in('H4','D'):
        # NY 17:00 の境目: NY時刻に7時間足す
        loc=m.t.dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None)+pd.Timedelta('7h')
        f='4h' if tf=='H4' else '1D'; key=loc.dt.floor(f); dur=pd.Timedelta(f)
        back=lambda x:(pd.DatetimeIndex(x)-pd.Timedelta('7h')).tz_localize('America/New_York',ambiguous=True,nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
    else:
        f=dict(M1='1min',M5='5min',M15='15min',H1='1h')[tf]; key=m.t.dt.floor(f); dur=pd.Timedelta(f); back=lambda x:pd.DatetimeIndex(x)
    g=m.groupby(key).agg({'o':'first','h':'max','l':'min','c':'last'})
    b=B(); b.t=back(g.index).values.astype('datetime64[ns]'); b.end=back(g.index+dur).values.astype('datetime64[ns]')
    b.o,b.h,b.l,b.c=(g[k].values.astype(float) for k in 'ohlc')
    n=len(g); tr=np.empty(n); tr[0]=b.h[0]-b.l[0]
    for i in range(1,n): tr[i]=max(b.h[i],b.c[i-1])-min(b.l[i],b.c[i-1])
    a=np.empty(n); a[0]=tr[0]
    for i in range(1,n): a[i]=a[i-1]*13/14+tr[i]/14
    a[:13]=np.nan; b.a=a; return b
def flip(b,s):
    if s>0: return b
    x=B(); x.t,x.end,x.a=b.t,b.end,b.a; x.o,x.h,x.l,x.c=-b.o,-b.l,-b.h,-b.c; return x
def piv(v,k):  # v の山: 左は「より大きい」、右は「以上」
    n=len(v); r=np.zeros(n,bool)
    w=np.lib.stride_tricks.sliding_window_view(v,k)
    r[k:n-k]=(v[k:n-k]>w[:n-2*k].max(1))&(v[k:n-k]>=w[k+1:n-k+1].max(1))
    return r
def dow(b,k=5):
    """上: 最高値より前の最後の谷を終値で割るまで。"""
    ph,pl=piv(b.h,k),piv(-b.l,k); n=len(b.c); st=np.zeros(n,int); s=0; ext=0
    for i in range(n):
        if s==0:
            H=np.nonzero(ph[:max(0,i-k+1)])[0]; L=np.nonzero(pl[:max(0,i-k+1)])[0]
            if len(H) and b.c[i]>b.h[H[-1]]: s,ext=1,i
            elif len(L) and b.c[i]<b.l[L[-1]]: s,ext=-1,i
        elif s==1:
            if b.h[i]>b.h[ext]: ext=i
            x=min(ext,i-k+1)
            j=next((q for q in range(x-1,-1,-1) if pl[q]),None)
            if j is not None and b.c[i]<b.l[j]: s,ext=-1,ext+int(np.argmin(b.l[ext:i+1]))
        else:
            if b.l[i]<b.l[ext]: ext=i
            x=min(ext,i-k+1)
            j=next((q for q in range(x-1,-1,-1) if ph[q]),None)
            if j is not None and b.c[i]>b.h[j]: s,ext=1,ext+int(np.argmax(b.h[ext:i+1]))
        st[i]=s
    return st
def calendar():
    c=pd.read_csv(HERE.parent/'data/calendar.csv',encoding='utf-8-sig',keep_default_na=False)
    c=c[(c.time_utc!='')&c.event.isin(['FOMC','CPI','PCE','NFP','GDP','BOJ'])]
    return np.sort(pd.to_datetime(c.date_utc+' '+c.time_utc).values.astype('datetime64[ns]'))
def spike(b,i,n,s):
    for u in range(max(1,i-n+1),i+1):
        if b.h[u]-b.l[u]>=3*b.a[u-1] and s*(b.c[u]-b.o[u])<0: return True
    return False
def reversal(m,htf='H4',ltf='M15',atlow=False,rsw=0,buf=.5,start=None,end=None):
    Hr,Lr=frame(m,htf),frame(m,ltf); st=dow(Hr); cal=calendar(); rows=[]
    J=np.searchsorted(Hr.end,Lr.end,side='right')-1; own=np.searchsorted(Hr.t,Lr.t,side='right')-1
    n=len(Lr.c); t0=max(1,int(np.searchsorted(Lr.t,np.datetime64('2022-01-07'))))
    for s in (1,-1):
        H,L=flip(Hr,s),flip(Lr,s); hp=np.nonzero(piv(H.h,5))[0]
        PH,PL=piv(L.h,3),piv(-L.l,3); PLr=piv(-L.l,rsw) if rsw else None
        found=[]
        def neck_done(e0,t,line):  # e0<u<t に、もう本物の抜けがあったか
            return any(L.c[u]>line(u)+.3*L.a[u] and L.c[u+1]>L.c[u] and L.c[u+1]>L.o[u+1] for u in range(e0+1,t))
        def add(kind,e,hit,top,low):
            sr=hit['sr']; stop=sr-buf*L.a[e]
            if L.l[hit['R']+1:e+1].size and L.l[hit['R']+1:e+1].min()<=stop: return
            if not L.c[e]>stop: return
            rr=(L.h[top]-L.c[e])/(L.c[e]-stop); T=Lr.end[e]; j=J[e]
            nw=bool((np.abs((cal-T)/np.timedelta64(1,'m'))<=60).any())
            fall=spike(Lr,e,4,s) or spike(Hr,j,6,s)
            band=s>0 and 158<=L.c[e]<=162
            over=L.h[top+1:e+1].max()>L.h[top]
            rows.append(dict(side='long' if s>0 else 'short',time=pd.Timestamp(T),etype=kind,pattern=hit['p'],entry=s*L.c[e],stop=s*stop,target=s*L.h[top],rr=rr,
              top=top,low=low,i=e,brk=hit['t'],news=nw,fall=fall,band=band,over=over,hp=int(hp[(hp+5<=j)][-1]),**{'p_'+k:hit[k] for k in('A','N','Hd','N2','R') if k in hit}))
        for t in range(t0,n-1):
            e=t+1; je=J[e]
            if je<0 or st[je]!=s or not L.a[t]>0: continue
            if not(L.c[e]>L.c[t] and L.c[e]>L.o[e]): continue
            j=J[t]; q=hp[hp+5<=j]
            if not len(q): continue
            x=int(np.searchsorted(Lr.t,Hr.t[q[-1]])); top=x+int(np.argmax(L.h[x:t+1]))
            if top>=t: continue
            low=top+1+int(np.argmin(L.l[top+1:t+1]))
            nh=[u for u in range(max(top+1,0),t-2) if PH[u]]; nl=[u for u in range(top+1,t-2) if PL[u]]
            hit=None
            cr=lambda f:L.c[t]>f(t)+.3*L.a[t] and L.c[t-1]<=f(t-1)+.3*L.a[t-1]
            # 逆三尊
            for N2 in nh[::-1][:10]:
                if N2+1>=t or hit: continue
                Rr=N2+1+int(np.argmin(L.l[N2+1:t]))
                if L.l[t]<L.l[Rr] or (rsw and not(PLr[Rr] and Rr+rsw<=t)): continue
                for Hd in ([low] if atlow else nl[-6:]):
                    if hit: break
                    if not(Hd<N2 and PL[Hd]) or L.h[Hd:t].max()>L.h[N2]: continue
                    if not L.l[Hd]<L.l[Rr]-.5*L.a[Rr] or L.l[Hd]>L.l[Hd:N2+1].min(): continue
                    for A in [u for u in nl if u<Hd][::-1][:10]:
                        N1=A+int(np.argmax(L.h[A:Hd+1]))
                        if not A<N1<Hd or not PH[N1] or L.l[A]>L.l[A:N1+1].min() or not L.l[Hd]<L.l[A]-.5*L.a[A]: continue
                        if min(L.h[N1],L.h[N2])<=max(L.l[A],L.l[Rr]): continue
                        if own[A]-own[top]<1 or t-Rr>Rr-A: continue
                        g=(L.h[N2]-L.h[N1])/(N2-N1); f=lambda u,a=L.h[N1],b=N1,g=g:a+g*(u-b)
                        if not cr(f) or f(A)<=L.l[A] or f(Rr)<=L.l[Rr] or neck_done(N2,t,f): continue
                        hit=dict(p='IHS',A=A,N=N1,Hd=Hd,N2=N2,R=Rr,sr=L.l[Rr],f=f,w=Rr-A,t=t); break
            if not hit:
                for N in nh[::-1]:
                    if hit: break
                    f=lambda u,v=L.h[N]:v
                    if N+1>=t or not cr(f): continue
                    Rr=N+1+int(np.argmin(L.l[N+1:t]))
                    if L.l[t]<L.l[Rr] or (rsw and not(PLr[Rr] and Rr+rsw<=t)): continue
                    if neck_done(N,t,f): continue
                    for A in [u for u in nl if u<N][::-1]:
                        if L.h[A+1:t].max()>L.h[N]: break
                        if L.l[A]>L.l[A:N+1].min() or abs(L.l[A]-L.l[Rr])>.5*L.a[Rr]: continue
                        bt=min(L.l[A],L.l[Rr])
                        if atlow and bt>L.l[low]: continue
                        if own[A]-own[top]<1 or t-Rr>Rr-A: continue
                        hit=dict(p='DB',A=A,N=N,R=Rr,sr=bt,f=f,w=Rr-A,t=t); break
            if not hit: continue
            k=len(rows); add('break',e,hit,top,low)
            if len(rows)==k: continue
            left=False; st0=hit['sr']-buf*L.a[e]; f=hit['f']
            for u in range(t+1,min(t+int(hit['w'])+1,n)):
                if L.l[u]<=st0 or L.c[u]<f(u)-.3*L.a[u] or L.h[u]>L.h[top] or st[J[u]]!=s: break
                if left and L.l[u]<=f(u)+.3*L.a[u] and f(u)<L.c[u] and L.c[u]>L.o[u] and L.c[u]>L.c[u-1]:
                    add('return',u,hit,top,low); break
                if L.l[u]>f(u)+.3*L.a[u]: left=True
    d=pd.DataFrame(rows)
    d['ok']=(d.rr>=2)&~d.news&~d.fall&~d.band&~d.over
    return d,(Hr,Lr,st,J)
if __name__=='__main__':
    m=load(); name,kw=sys.argv[1],eval(sys.argv[2]); d,_=reversal(m,**kw); d.to_pickle(HERE/f'tmp_{name}.pkl'); print(name,len(d),d.ok.sum())
