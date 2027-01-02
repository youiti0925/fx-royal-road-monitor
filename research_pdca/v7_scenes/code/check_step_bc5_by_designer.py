"""実験。観測専用 / READY通知不可 / 売買未使用。BC5(K23 一瞬のひげだけ除き、まとめて数える)を、係のコードを使わずに1分足から数え直す(勝ち負けは無い)。"""
import pandas as pd, numpy as np, glob
t=pd.concat([pd.read_csv(f'research_pdca/v7_scenes/tables/step_bc5_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True)
m=pd.concat([pd.read_csv(f) for f in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')+glob.glob('data/ohlc/fxcm_m1_gapfill/USDJPY_m1_202[1234]*.csv.gz'))]);c=m.columns[0]
m[c]=pd.to_datetime(m[c],utc=True,format='%m/%d/%Y %H:%M:%S.%f');m=m[m[c]<'2024-02-01'];m=m.drop_duplicates(c).sort_values(c).set_index(c);print(list(m.columns))
g=lambda w:[q for q in m.columns if q.lower() in(f'bid{w}',f'bid_{w}',f'bid_{w[0]}',w)][0]
H=m.groupby(m.index.floor('h')).agg(h=(g('high'),'max'),l=(g('low'),'min'),c=(g('close'),'last'))
H['atr']=pd.concat([H.h-H.l,(H.h-H.c.shift()).abs(),(H.l-H.c.shift()).abs()],axis=1).max(axis=1).ewm(alpha=1/14,adjust=False).mean()
Q=m.groupby(m.index.floor('15min')).agg(h=(g('high'),'max'),l=(g('low'),'min'),c=(g('close'),'last'));PC=Q.c.shift()
Q['atr']=pd.concat([Q.h-Q.l,(Q.h-PC).abs(),(Q.l-PC).abs()],axis=1).max(axis=1).ewm(alpha=1/14,adjust=False).mean();qi=Q.index+pd.Timedelta(minutes=15);qa=Q.atr.values
N_=6
def mine(T,px,sc,mu=1.,M=2.,k=.5,band=.03):
    b=H[H.index+pd.Timedelta(hours=1)<=T].iloc[-480:];hi,lo,cl,at=(b[x].values for x in('h','l','c','atr'))
    s=np.where(cl>px+band,1,np.where(cl<px-band,-1,0));G=[];i=max(1,len(cl)-240);E=1e-9
    while i<len(cl):   # 止まった触れ: 前の終値が帯の外、触れて、N本以内に同じ側へ ATR×1 離れて終わる
        x=s[i-1]
        if x==0 or lo[i]>px+band+E or hi[i]<px-band-E:i+=1;continue
        nx=min(len(cl),i+N_)
        for j in range(i,min(len(cl),i+N_)):
            if x*(cl[j]-px)>=at[j]-E and s[j]==x:
                if G and i-G[-1][0]<=6:G[-1][1]=i
                else:G.append([i,i])
                nx=j+1;break
            if s[j]==-x:nx=j+1;break
        i=nx
    d=np.abs(cl-px);S=[]
    for j,(f,l) in enumerate(G):
        u=slice(G[j-1][1]+1 if j else 0,f);v=slice(l+1,G[j+1][0] if j+1<len(G) else len(s));a=s[u][::-1];z=s[v];da=d[u][::-1];dz=d[v]
        if not a.any() or not z.any():continue
        x,y=a[np.flatnonzero(a)[0]],z[np.flatnonzero(z)[0]]
        far=lambda e,dd,x:dd[:(np.flatnonzero(e==-x)[0] if (e==-x).any() else len(e))][(e==x)[:(np.flatnonzero(e==-x)[0] if (e==-x).any() else len(e))]].max()
        if x==y and far(a,da,x)>=k*at[f]-1e-9 and far(z,dz,y)>=k*at[f]-1e-9:S.append((f,l,x))
    tb=lambda i:0<=i<len(cl) and lo[i]<=px+band+E and hi[i]>=px-band-E
    def spike(f,l,x,mu):
        if f!=l or tb(f-1) or tb(f+1) or s[f]!=x:return False
        return ((px-lo[f]) if x>0 else (hi[f]-px))>mu*at[f-1]+E
    N=[q for q in S if not spike(*q,mu)];n=0;p=None
    for q in N:
        if p is not None:
            gap=d[p[1]+1:q[0]];e=b.index[p[0]]+pd.Timedelta(hours=1);A=qa[qi.searchsorted(e,'right')-1] if sc=='M15' else at[p[0]]
            if not(len(gap) and gap.max()>=M*A-1e-9):p=q;continue
        n+=1;p=q
    return len(S),len(N),n
o4=pd.concat([pd.read_csv(f'research_pdca/v7_scenes/tables/step_bc3_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True)
o2=pd.concat([pd.read_csv(f'research_pdca/v7_scenes/tables/step_bc2_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True)
o1=pd.concat([pd.read_csv(f'research_pdca/v7_scenes/tables/step_bc_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True)
for o in(o4,o2,o1):t=t.merge(o[['id']+[c for c in o if c not in t.columns]],on='id')
for k in('a','b','c1h','c4h','cyen','d'):
    q=t[t[f'bc2_{k}_c1'].notna()];r=[]
    for M in('1','05'):
        n=(q[f'bc2_{k}_c1']=='○').astype(int)+(q[f'bc5_{k}_stops_both{M}_k05']>=3)+(q[f'bc2_{k}_c3']=='○')+(q[f'bc3_{k}_breaks_all']<3)
        r.append((M,int((n!=q[f'bc5_{k}_n_{M}_k05']).sum()),int((n==4).sum())))
    print(k,'(倍率,○の数の違い,4つ全部)',r)
for k in('cyen','c1h'):
    z=t[t[f'bc3_{k}_n_all_k05']==4]
    for mu,M in((1.,'1'),(.5,'05')):
        R=np.array([mine(pd.Timestamp(a,tz='UTC'),p,sc,mu) for a,p,sc in zip(z.time_utc,z[f'bc_{k}_px'],z.bc_a_tf)])
        for i,c_ in((1,f'bc5_{k}_stops_nowick{M}_k05'),(2,f'bc5_{k}_stops_both{M}_k05')):print(len(z),c_,'違い',int((R[:,i]!=z[c_].values).sum()))
