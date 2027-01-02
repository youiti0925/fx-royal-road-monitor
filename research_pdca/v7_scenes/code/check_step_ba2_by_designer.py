"""実験。観測専用 / READY通知不可 / 売買未使用。BA2 の損切り s5・利確 t6 を別に計算し直す(勝ち負けは無い)。1分足から作った5分足の終値で、利確の線がもう越えられていたかも数える。"""
import pandas as pd,numpy as np,glob
D='research_pdca/v7_scenes/tables/';R=lambda p:pd.concat([pd.read_csv(f'{D}{p}_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True).set_index('id')
a=R('step_ba');b=R('step_ba2').loc[a.index];sg=np.where(a.side=='買い',1,-1);ent=a.entry
w=sg*(ent-b.s5_px)*100;print('行',len(b),'s5 の幅の違い',int(((w-b.s5_pips).abs()>.06).sum()),'置けない',int((w<=0).sum()),'3pips 未満',int((w<3).sum()),'5pips 未満',int((w<5).sum()))
d=b.line_class.str.contains('斜め');o=sg*(a.line_now-b.s5_px)*100;print('斜め',int(d.sum()),'線から ATR 半分に足りない',int((d&(o<.5*a.atr_m5_pips-.06)).sum()))
for k in('t5','t6'):
    r=sg*(b[k+'_px']-ent)*100;q=r/w;print(k,'2倍以上',int((q>=2).sum()),'表',int((b['K56_s5_'+k]=='○').sum()),'食い違い',int(((q>=2)!=(b['K56_s5_'+k]=='○')).sum()),'3pips 未満',int((r<3).sum()))
m=pd.concat([pd.read_csv(f) for f in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz')+glob.glob('data/ohlc/fxcm_m1_gapfill/USDJPY_m1_202[234]*.csv.gz'))]);c=m.columns[0]
m[c]=pd.to_datetime(m[c],utc=True,format='%m/%d/%Y %H:%M:%S.%f');m=m[m[c]<'2024-02-01'];m=m.drop_duplicates(c).sort_values(c).set_index(c)
C=m.groupby(m.index.floor('5min')).BidClose.last();E=C.index+pd.Timedelta(minutes=5);v=C.values;T=pd.to_datetime(a.time_utc,utc=True);j=E.searchsorted(T,side='right');i0=E.searchsorted(T-pd.Timedelta(hours=3),side='right')
for k in('t5','t6'):
    x=np.array([((v[i:n]-p)*s>=.01-1e-9).any() if n>i and p==p else False for i,n,p,s in zip(i0,j,b[k+'_px'],sg)]);g=(b['K56_s5_'+k]=='○').values
    print(k,'直前3時間に5分足の終値がもう1pip以上越えている',int(x.sum()),'うち2倍以上と答えた行',int((x&g).sum()),'種類',b[k+'_src'][x].value_counts().head(5).to_dict())
