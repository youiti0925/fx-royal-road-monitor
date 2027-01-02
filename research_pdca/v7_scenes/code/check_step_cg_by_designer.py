"""実験。観測専用。三つの山・底の名前と首を、1分足から別の書き方で作り直して表と比べる(手順CG)。勝ち負けは計算しない。"""
import glob, numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
n=r('step_cg_items.csv.gz'); s=r('step_bi_table.csv.gz')[['time_utc','side','tf']].loc[n.index]
P=[]
for f in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
    x=pd.read_csv(f,usecols=['DateTime','BidOpen','BidHigh','BidLow','BidClose']); x['DateTime']=pd.to_datetime(x.DateTime,format='%m/%d/%Y %H:%M:%S.%f'); P.append(x[x.DateTime<'2024-02-01'])
m=pd.concat(P).drop_duplicates('DateTime').set_index('DateTime').sort_index(); m.columns=list('ohlc')
B={}
for tf,k in (('M5','5min'),('M15','15min')):
    b=m.resample(k,label='right',closed='left').agg(dict(o='first',h='max',l='min',c='last')).dropna(); pc=b.c.shift()
    b['a']=pd.concat([b.h-b.l,(b.h-pc).abs(),(b.l-pc).abs()],axis=1).max(axis=1).ewm(alpha=1/14,adjust=False).mean(); B[tf]=b
def triple(b,k,sg,w=2):
    z=b.iloc[max(0,k-210):k]; x=(z.h if sg>0 else -z.l).values; y=(z.l if sg>0 else -z.h).values; c=(z.c if sg>0 else -z.c).values; A=z.a.iloc[-1]; p=[]
    for i in range(len(z)-w-1,w-1,-1):
        if all(x[i]>=x[i-j] and x[i]>=x[i+j] for j in range(1,w+1)): p.append(i)
        if len(p)==3: break
    if len(p)<3: return None
    a,q,e=p[::-1]; v=x[[a,q,e]]
    if min(q-a,e-q)<2 or v.max()-v.min()>.5*A+1e-6 or v[1]-max(v[0],v[2])>=.5*A-1e-6: return None
    nk=min(y[a+1:q].min(),y[q+1:e].min()); return v.max(),sg*nk
T=n[n.K38_name.str.contains('三つ')&~n.K38_name.str.contains('超えた|割った')]; rs=np.random.RandomState(7); ids=rs.choice(T.index,200,replace=False); bad=[]
for i in ids:
    b=B[s.tf[i]]; k=b.index.searchsorted(pd.Timestamp(s.time_utc[i]),side='right'); g=triple(b,k,1 if '山' in n.K38_name[i] else -1)
    if g is None or abs(g[1]-float(n.triple_neck[i]))>.0006: bad.append((i,s.tf[i],n.K38_name[i],g,n.triple_neck[i]))
print('三つの山・底を 200 行作り直した。違い',len(bad),bad[:8])
L=n[n.line_overlap!='']; ov=pd.to_numeric(L.line_overlap); print('線の型',len(L),'重なり0.5以上',int((ov>=.5).sum()),'K23',n.K23.value_counts().to_dict())
