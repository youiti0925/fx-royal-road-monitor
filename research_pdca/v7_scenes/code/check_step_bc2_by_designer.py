"""実験。観測専用 / READY通知不可 / 売買未使用。BC2(K23 の4条件)を別に計算し直す(勝ち負けは無い)。止めと抜けは、1分足から1時間足を作り直し、係のコードを使わずに数える。"""
import pandas as pd, numpy as np, glob
t=pd.concat([pd.read_csv(f'research_pdca/v7_scenes/tables/step_bc2_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True)
for k in('a','b','c1h','c4h','cyen','d'):
    p='bc2_'+k;h=t[p+'_c1'].notna();q=t[h];o='○'
    yen=(q[f'bc_{k}_px']-q[f'bc_{k}_px'].round()).abs()*100
    r={'行':len(q),'キリ番(20pips)の違い':int(((yen<=20+1e-6)!=(q[p+'_c3']==o)).sum()),'抜け<3の違い':int(((q[p+'_breaks']<3)!=(q[p+'_c4']==o)).sum())}
    for z in('k05','k10'):
        n=(q[p+'_c1']==o).astype(int)+(q[p+'_stops_'+z]>=3)+(q[p+'_c3']==o)+(q[p+'_breaks']<3)
        r[z]=f"○の数の違い{int((n!=q[p+'_n_'+z]).sum())} 4つ全部{int((n==4).sum())}"
    print(k,r)
m=pd.concat([pd.read_csv(f) for f in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')+glob.glob('data/ohlc/fxcm_m1_gapfill/USDJPY_m1_202[1234]*.csv.gz'))]);c=m.columns[0]
m[c]=pd.to_datetime(m[c],utc=True,format='%m/%d/%Y %H:%M:%S.%f');m=m[m[c]<'2024-02-01'];m=m.drop_duplicates(c).sort_values(c).set_index(c);print(list(m.columns))
g=lambda w:[q for q in m.columns if q.lower() in(f'bid{w}',f'bid_{w}',f'bid_{w[0]}',w)][0]
H=m.groupby(m.index.floor('h')).agg(h=(g('high'),'max'),l=(g('low'),'min'),c=(g('close'),'last'))
H['atr']=pd.concat([H.h-H.l,(H.h-H.c.shift()).abs(),(H.l-H.c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
def mine(T,px,band,k=.5):
    frm=None;b=H[H.index+pd.Timedelta(hours=1)<=T].iloc[-240:];hi,lo,cl,at=(b[x].values for x in('h','l','c','atr'))
    s=np.where(cl>px+band,1,np.where(cl<px-band,-1,0));hit=np.flatnonzero((hi>=px-band)&(lo<=px+band));G=[]
    for i in hit:
        if G and i-G[-1][0]<=6:G[-1][1]=i
        else:G.append([i,i])
    st=0
    for j,(f,l) in enumerate(G):
        a=s[(G[j-1][1]+1 if j else 0):f][::-1];z=s[l+1:(G[j+1][0] if j+1<len(G) else len(s))]
        d=np.abs(cl-px);da=d[(G[j-1][1]+1 if j else 0):f][::-1];dz=d[l+1:(G[j+1][0] if j+1<len(G) else len(s))]
        if not a.any() or not z.any():continue
        x,y=a[np.flatnonzero(a)[0]],z[np.flatnonzero(z)[0]]
        ok=x==y and da[a==x].max()>=k*at[f] and dz[z==y].max()>=k*at[f];st+=ok
        if ok and frm is None:frm=f
    nz=np.flatnonzero(s);fl=[nz[i] for i in range(1,len(nz)) if s[nz[i]]!=s[nz[i-1]]];n=0;q=None
    for i in fl:
        if q is None or i-q>2:n+=1;q=i
    n2=0;q=None
    for i in fl:
        if frm is not None and i>=frm-1 and (q is None or i-q>2):n2+=1;q=i
    return st,n,n2
x=t[t.bc2_cyen_c1.notna()].sample(600,random_state=11);R=np.array([mine(pd.Timestamp(a,tz='UTC'),p,.03) for a,p in zip(x.time_utc,x.bc_cyen_px)])
d=R[:,0]-x.bc2_cyen_stops_k05.values;e=R[:,1]-x.bc2_cyen_breaks.values
print('1円ちょうど 600行: 止め 同じ',int((d==0).sum()),'1違い',int((abs(d)==1).sum()),'2以上',int((abs(d)>1).sum()),'| 3回以上の答えが同じ',int(((R[:,0]>=3)==(x.bc2_cyen_stops_k05>=3)).sum()))
print('抜け 同じ',int((e==0).sum()),'1違い',int((abs(e)==1).sum()),'2以上',int((abs(e)>1).sum()),'| 3回未満の答えが同じ',int(((R[:,1]<3)==(x.bc2_cyen_breaks<3)).sum()),'私の方が多い',int((e>0).sum()))
f=R[:,2]-x.bc2_cyen_breaks.values
print('抜け(最初の止めから後だけ) 同じ',int((f==0).sum()),'1違い',int((abs(f)==1).sum()),'2以上',int((abs(f)>1).sum()),'| 3回未満の答えが同じ',int(((R[:,2]<3)==(x.bc2_cyen_breaks<3)).sum()))
w=(R[:,1]>=3)&(x.bc2_cyen_breaks<3).values;print('全部数えると3回以上なのに表は3回未満',int(w.sum()),'うち4つ全部○',int((w&(x.bc2_cyen_n_k05==4).values).sum()),'/',int((x.bc2_cyen_n_k05==4).sum()))
y=t[(t.bc2_cyen_n_k05==4)|(t.bc2_c1h_n_k05==4)]
for k in('cyen','c1h'):
    z=t[t[f'bc2_{k}_n_k05']==4];Q=np.array([mine(pd.Timestamp(a,tz='UTC'),p,.03) for a,p in zip(z.time_utc,z[f'bc_{k}_px'])])
    print(k,'4つ全部○',len(z),'私の数えで止め3回以上',int((Q[:,0]>=3).sum()),'抜けを全部数えると3回以上',int((Q[:,1]>=3).sum()))
