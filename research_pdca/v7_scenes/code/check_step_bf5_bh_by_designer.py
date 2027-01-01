"""実験。観測専用 / READY通知不可 / 売買未使用。BF5(実体の端から測る振れ)と BH(大下げ・K08・K01 の数)を、係のコードを使わずに作り直す(勝ち負けは無い)。"""
import pandas as pd,numpy as np,glob
D='research_pdca/v7_scenes/tables/'
L=[]
for x in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
    m=pd.read_csv(x,usecols=['DateTime','BidOpen','BidHigh','BidLow','BidClose']);m['t']=pd.to_datetime(m.DateTime,utc=True,format='%m/%d/%Y %H:%M:%S.%f');L.append(m[m.t<'2024-02-01'].drop(columns='DateTime'))
m=pd.concat(L).drop_duplicates('t').sort_values('t').set_index('t')
def bars(r):
    H=m.groupby(m.index.floor(r)).agg(o=('BidOpen','first'),h=('BidHigh','max'),l=('BidLow','min'),c=('BidClose','last'))
    H['atr']=pd.concat([H.h-H.l,(H.h-H.c.shift()).abs(),(H.l-H.c.shift()).abs()],axis=1).max(axis=1).ewm(alpha=1/14,adjust=False).mean();return H
B={'M5':bars('5min'),'M15':bars('15min'),'H1':bars('1h')};W={'M5':5,'M15':15,'H1':60}
I=pd.concat([pd.read_csv(D+'items45_halfyear.csv.gz',comment='#',low_memory=False),pd.read_csv(D+'items45_2y_extra.csv',comment='#',low_memory=False)])[['id','K34','K34_why','K08','K08_why']]
f=pd.read_csv(D+'step_bf5_table.csv.gz',comment='#',low_memory=False).merge(I[['id','K34_why']],on='id');k=f[f.K34=='○']
ok=bad=miss=0;ex=[];cnt={.5:0,1.:0}
for r in k.itertuples():
    H=B[r.tf];T=pd.Timestamp(r.time_utc,tz='UTC');n=H.index.searchsorted(T-pd.Timedelta(minutes=W[r.tf]),side='right')
    q=pd.Series([r.K34_why]).str.extract(r'([\d.]+)と([\d.]+)の差').iloc[0].astype(float).values;top='山' in r.K34_why
    o,h,l,c=(H[x].values[max(0,n-400):n] for x in'ohlc');e=h if top else l;nb=int(r.k34_mid_bars);best=None
    for j in range(len(e)-1,nb,-1):
        i=j-nb-1
        if {round(e[i],3),round(e[j],3)}=={round(q[0],3),round(q[1],3)}:best=(i,j);break
    if best is None:miss+=1;continue
    i,j=best;mid=c[i+1:j]
    if top:near=min(max(o[i],c[i]),max(o[j],c[j]));d=near-mid.min()
    else:near=max(min(o[i],c[i]),min(o[j],c[j]));d=mid.max()-near
    v=d/H.atr.values[n-1]
    if abs(v-r.k34_mid_body_atr)<.03:ok+=1
    else:bad+=1;ex.append((r.id,round(v,2),r.k34_mid_body_atr))
print('BF5 K34○',len(k),'同じ',ok,'違う',bad,'見つからない',miss,ex[:5]);print('○の数',int((k.k34_mid_body_atr>=.5).sum()),(f.K34_body05=='○').sum(),int((k.k34_mid_body_atr>=1).sum()),(f.K34_body10=='○').sum())
b=pd.read_csv(D+'step_bh_table.csv.gz',comment='#',low_memory=False);H=B['H1']
for d,nb in((3,72),(5,120)):
    df=[]
    for r in b.itertuples():
        n=H.index.searchsorted(pd.Timestamp(r.time_utc,tz='UTC')-pd.Timedelta(hours=1),side='right')
        if n<nb:df.append(np.nan);continue
        h=H.h.values[n-nb:n];l=H.l.values[n-nb:n];df.append(100*(np.maximum.accumulate(h)-l).max())
    x=(pd.Series(df)-b[f'k06_fall{d}d_pips']).abs();print(d,'日の下げ 違い',int((x>.15).sum()),'作れない',int(pd.isna(df).sum()))
b=b.merge(I[['id','K08']],on='id');print('K08 元と同じ',int((b.K08_orig==b.K08).sum()))
s=np.where(b.side=='買い','下','上');F=lambda c:(b[c]==s)
st=(b.K08=='○')&~(F('k08_d_flow')|F('k08_d_shape')|F('k08_h4_flow')|F('k08_h4_shape'))
print('○→× の形(日足・4時間足の流れか形が逆)',int(((b.K08=='○')&~st).sum()),'表',int(((b.K08_orig=='○')&(b.K08_strict_fs=='×')).sum()))
print(pd.crosstab(b.K08_orig,[b.K08_strict_fs,b.K08_strict_flow]).to_string())
print('様子見だけで○:',int(((b.K08=='○')&~b.k08_d_flow.isin(['上','下'])&~b.k08_h4_flow.isin(['上','下'])).sum()),'strict_fs で',int(((b.K08_strict_fs=='○')&~b.k08_d_flow.isin(['上','下'])&~b.k08_h4_flow.isin(['上','下'])).sum()))
g=(b[['k01_rate','k01_cb','k01_fx','k01_risk']]=='合う').sum(axis=1);a=(b[['k01_rate','k01_cb','k01_fx','k01_risk']]=='逆').sum(axis=1)
print('K01_agree の違い',int((np.where(g+a==0,'分からない',np.where(g>a,'○','×'))!=b.K01_agree).sum()),b.K01_agree.value_counts().to_dict(),'逆が2つ以上で○',int(((a>=2)&(b.K01_agree=='○')).sum()))
