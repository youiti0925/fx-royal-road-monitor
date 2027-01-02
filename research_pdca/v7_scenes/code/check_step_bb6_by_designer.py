"""実験。観測専用 / READY通知不可 / 売買未使用。BB6 の「触れは場面の足の帯、終値は線の足の帯」で測ったひげを、係のコードを使わずに 1 分足から作り直す(水平の線だけ。勝ち負けは無い)。"""
import pandas as pd, numpy as np, glob
D='research_pdca/v7_scenes/tables/'
b=pd.read_csv(D+'step_bb6_rows.csv.gz',dtype=str,keep_default_na=False)
I=pd.concat([pd.read_csv(D+f,comment='#',low_memory=False,usecols=['id','rep_type','rep_line_px']) for f in('items45_halfyear.csv.gz','items45_2y_extra.csv')])
L=[]
for x in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
    m=pd.read_csv(x,usecols=['DateTime','BidOpen','BidHigh','BidLow','BidClose']);m['t']=pd.to_datetime(m.DateTime,utc=True,format='%m/%d/%Y %H:%M:%S.%f');L.append(m[m.t<'2024-02-01'])
m=pd.concat(L).drop_duplicates('t').sort_values('t').set_index('t')
def bars(f):
    k=m.index.floor(f);g=m.groupby(k).agg(o=('BidOpen','first'),h=('BidHigh','max'),l=('BidLow','min'),c=('BidClose','last'))
    p=g.c.shift();tr=np.maximum(g.h,p.fillna(g.h))-np.minimum(g.l,p.fillna(g.l));g['atr']=tr.ewm(alpha=1/14,adjust=False).mean();return g
B=bars('5min');T={'M5':B,'M15':bars('15min'),'H1':bars('1h')};F={'M5':5,'M15':15,'H1':60,'H4':240};E=1e-9
ix=B.index;o,h,l,c=(B[k].values for k in'ohlc')
t=b.merge(I,on='id');t=t[(t.rep_type==4)&(t.k24_reject3c_touch_t!='')];print('水平で触れた行',len(t),'足の種類',t.scene_tf.value_counts().to_dict())
bad={'05':0,'10':0};n=0;ex=[];bb=0;early=0
for r in t.itertuples():
    A=T.get(r.scene_tf)
    if A is None:continue
    now=pd.Timestamp(r.time_utc,tz='UTC');e=ix.searchsorted(now)-1;q=ix.searchsorted(pd.Timestamp(r.k24_reject3c_touch_t,tz='UTC'))-1
    a=A.atr.values[A.index.searchsorted(now-pd.Timedelta(minutes=F[r.scene_tf]),'right')-1];w=.25*a;w5=.25*B.atr.values[B.index.searchsorted(now-pd.Timedelta(minutes=5),'right')-1];s=1 if r.side=='買い'else -1;v=r.rep_line_px;n+=1;got={'05':False,'10':False}
    for j in range(q,e+1):
        near=l[j] if s>0 else h[j];wk=s*((min(o[j],c[j]) if s>0 else max(o[j],c[j]))-near);bd=abs(c[j]-o[j])
        if s*(near-v)<=w+E and s*(c[j]-v)>w5+E and wk>E:
            for k,mu in(('05',.5),('10',1.)):got[k]|=wk>=mu*bd-E
    for k in bad:
        if ('○' if got[k] else '×')!=getattr(r,'k24_reject3c_wick'+k):
            bad[k]+=1
            if len(ex)<6:ex.append((r.id,k,r.time_utc,round(w*100,2)))
print('確かめた行',n,'違い',bad,ex)
for k in('05','10'):print(k,b['k24_reject3c_wick'+k].value_counts().to_dict(),'後で戻る',b[f'k24_reject3c_wick{k}_after_lost'].value_counts().to_dict(),'前○→今×',int(((b['k24_reject2_wick'+k]=='○')&(b['k24_reject3c_wick'+k]!='○')).sum()))
print('大きい実体が前にも',b.k24_body_before.value_counts().to_dict())
