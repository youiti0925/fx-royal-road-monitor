"""AI(設計)の確かめ。step_dh_sameline の水平・首の行を、表と1分足だけから計算し直す。勝ち負けは計算しない。観測専用。"""
import glob, numpy as np, pandas as pd
T='research_pdca/v7_scenes/tables/'
rd=lambda f:pd.read_csv(T+f,comment='#',dtype=str,keep_default_na=False)
m=pd.concat([pd.read_csv(f,usecols=['DateTime','BidOpen','BidHigh','BidLow','BidClose']) for f in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz'))])
m['t']=pd.to_datetime(m.DateTime,format='%m/%d/%Y %H:%M:%S.%f'); m=m[m.t<'2024-02-01'].drop_duplicates('t').sort_values('t').set_index('t')
b=m.resample('5min',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna()
pc=b.BidClose.shift(); tr=pd.concat([b.BidHigh-b.BidLow,(b.BidHigh-pc).abs(),(b.BidLow-pc).abs()],axis=1).max(axis=1); atr=tr.ewm(alpha=1/14,adjust=False).mean()
y=rd('step_cy_trades.csv.gz'); y['t']=pd.to_datetime(y['入る時刻_utc']); s=rd('step_dh_sameline.csv.gz').set_index('id'); y['px']=s['線の値段_入る時'].reindex(y.id).astype(float).values; y['sl']=s['斜め'].reindex(y.id).values
pool=y[y.CY!='落ちた'].sort_values('t'); flat=y[y.sl=='×']; e=b.index.values; c=b.BidClose.values
n=bad_x=bad_n=0; only=0
for r in flat.sample(400,random_state=7).itertuples():
    i=np.searchsorted(e,r.t.to_datetime64(),'right'); a=np.searchsorted(e,(r.t-pd.Timedelta('24h')).to_datetime64(),'right')
    g=np.sign(np.round(c[a:i]-r.px,6)); g=g[g!=0]; x=int((np.diff(g)!=0).sum()); bad_x+=x!=int(s.at[r.id,'line_cross_n24'])
    p=pool[(pool.t<r.t)&(pool.t>=r.t-pd.Timedelta('24h'))]
    if (p.sl=='○').any():
        # 斜めの行は今の時刻の値段が要るので、水平・首どうしの数が表の数を超えない事だけを見る
        k=int(((p.sl=='×')&((p.px-r.px).abs()<=.5*atr.values[i-1]+1e-9)).sum()); bad_n+=k>int(s.at[r.id,'same_line_prev_n_all_near']); only+=1
    else: bad_n+=int(((p.px-r.px).abs()<=.5*atr.values[i-1]+1e-9).sum())!=int(s.at[r.id,'same_line_prev_n_all_near'])
    n+=1
print('見た',n,'またぎ回数の違い',bad_x,'前の回数の違い',bad_n,'(斜めの前の行がある',only,')')
k=s.loc[pool.id]; print('前の回数 1以上',(k.same_line_prev_n_all.astype(int)>0).sum(),(k.same_line_prev_n_all_near.astype(int)>0).sum(),len(k))
mm=pool[pool['数える組']=='主'].id; print('主のまたぎ回数 25/50/75/90%',k.loc[mm].line_cross_n24.astype(int).quantile([.25,.5,.75,.9]).tolist())
