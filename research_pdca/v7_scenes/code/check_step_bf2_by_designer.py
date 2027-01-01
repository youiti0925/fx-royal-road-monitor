"""実験。観測専用 / READY通知不可 / 売買未使用。BF2 の K06(急落)を1分足から別に計算し直す。係のコードは使わない。勝ち負けは無い。"""
import pandas as pd,numpy as np,glob
b=pd.read_csv('research_pdca/v7_scenes/tables/step_bf2_table.csv.gz',comment='#',low_memory=False)
m=pd.concat([pd.read_csv(f) for f in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')+glob.glob('data/ohlc/fxcm_m1_gapfill/USDJPY_m1_202[1234]*.csv.gz'))]);c=m.columns[0]
m[c]=pd.to_datetime(m[c],utc=True,format='%m/%d/%Y %H:%M:%S.%f');m=m[m[c]<'2024-02-01'];m=m.drop_duplicates(c).sort_values(c).set_index(c)
def bars(r):
    H=m.groupby(m.index.floor(r)).agg(h=('BidHigh','max'),l=('BidLow','min'),c=('BidClose','last'));H['atr']=pd.concat([H.h-H.l,(H.h-H.c.shift()).abs(),(H.l-H.c.shift()).abs()],axis=1).max(axis=1).ewm(alpha=1/14,adjust=False).mean();return H
h1,h4=bars('1h'),bars('4h');same=0;out=[]
for r in b.itertuples():
    T=pd.Timestamp(r.time_utc,tz='UTC');i=h1.index.searchsorted(T-pd.Timedelta(hours=1),side='right');j=h4.index.searchsorted(T-pd.Timedelta(hours=4),side='right')
    if i<1 or j<15:out.append(('足りない',np.nan));continue
    e=h1.index[i-1]+pd.Timedelta(hours=1);w=h1.iloc[:i];w=w[w.index>=e-pd.Timedelta(hours=24)]
    d=(w.h.cummax()-w.l).max();u=(w.h-w.l.cummin()).max();a=h4.atr.iloc[h4.index.searchsorted(e-pd.Timedelta(hours=28),side='right')-1]  # ATR は 24 時間の窓の前の値(upper.sharp_move と同じ決まり)
    out.append(('急落' if d>=3*a and d>=u else '急騰' if u>=3*a and u>d else 'なし',max(d,u)/a))
x=pd.DataFrame(out,columns=['mine','k'],index=b.index);d=x.mine!=b.K06_now_state
print('状態の違い',int(d.sum()),'/',len(b),pd.crosstab(x.mine,b.K06_now_state).to_string(),'\n違う行の倍率',x.k[d].describe().to_dict())
k=np.where((b.side=='買い')&(x.mine=='急落'),'×','○');print('K06_now の違い',int((k!=b.K06_now).sum()))
