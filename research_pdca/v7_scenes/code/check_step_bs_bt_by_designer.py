"""実験。観測専用 / READY通知不可 / 売買未使用。BS(線の反対側・K06)と BT(三角の j3・xB・xC・xD、K14)を別に作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False)
m,_=load();m=m.set_index('t');g=m.resample('5min',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();x=g.index.values;H,L,C=g.BidHigh.values,g.BidLow.values,g.BidClose.values
p=pd.Series(C).shift().fillna(C[0]).values;atr=pd.Series(np.maximum(H-L,np.maximum(abs(H-p),abs(L-p)))).ewm(alpha=1/14,adjust=False).mean().values;sma=pd.Series(C).rolling(20).mean().values
# BS 1:主の e2 で、入る値段が入る時刻の線の反対側か(1 場面 1 行)
l=R('step_bs_line.csv.gz');a=R('step_bp_main.csv');q=a[a['形']=='e2'].merge(l,on='id');s=q.side_x.map({'買い':1,'売り':-1}) if 'side_x' in q else q.side.map({'買い':1,'売り':-1})
w=100*s*(q['入る値段']-q.line_at_entry);print('主 e2',len(q),'延ばした線の反対側',int((w<0).sum()),'一番近い',round(w.min(),2),'引いた足',q.line_tf.value_counts().to_dict())
h=q[q.line_px_break.ne(q.line_at_entry)];print('線の値段が抜けと入るで違う行',len(h))
# BS 2:K06
k=R('step_bs_k06.csv.gz');z=k.side=='買い';f=z&(k.br_fall_atr>=3);print('下げ3倍以上の買い',int(f.sum()),'今×',int((k.K06_now=='×').sum()),'fix×',int((k.K06_fix=='×').sum()),'上げた後だけ×',int((k.K06_fix_after_rise_only=='×').sum()))
# BT 1:K14 の 5 分足の直し
b=R('step_bt_k14.csv.gz').merge(R('step_bi_table.csv.gz')[['id','time_utc','side','k14_m5_px']],on='id').merge(R('step_bi3_table.csv.gz')[['id','k14_m5_age']],on='id');e=np.searchsorted(x,pd.to_datetime(b.time_utc).values,'right')-1;bad=0
for i in range(len(b)):
    v=1 if b.side[i]=='買い' else -1;src=L if v>0 else H;j=e[i]-int(b.k14_m5_age[i]);c=[y for y in(j-1,j,j+1) if y<len(src) and abs(src[y]-b.k14_m5_px[i])<1.1e-3]
    bad+=(v*(C[c[0]+1:e[i]+1]-b.k14_m5_px[i])<-1e-9).any()!=(b.k14_m5_held_fix[i]=='×')
print('K14 5分足の直した列 違い',bad,'/',len(b))
# BT 2:三角の降りる合図
t=R('step_bt_tri.csv.gz');n=dict(xB=0,xC=0,xD=0,px=0);show=[]
T=m.index.values;BO=m.BidOpen.values;AO=m.AskOpen.values
for r in t.itertuples():
    v=1 if r.side=='買い' else -1;e0=np.searchsorted(x,np.datetime64(r.entry_t),'right');arm=v*(C[e0-1]-sma[e0-1])>0;got=None
    for i in range(e0,min(e0+60000,len(C))):
        y=v*(C[i]-sma[i]);
        if y>0:arm=True
        elif y<0 and arm:got=x[i];break
    if str(got)[:16]!=str(r.after_xC_cond_t)[:16].replace(' ','T'):n['xC']+=1;show.append((r.id,str(got)[:16],r.after_xC_cond_t))
    for c in('xB','xC','xD'):
        et=getattr(r,f'after_{c}_exit_t')
        if isinstance(et,str):
            i=np.searchsorted(T,np.datetime64(et));o=(BO if v>0 else AO)[i];n['px']+=abs(o-getattr(r,f'after_{c}_exit_px'))>1e-6
print('三角 xC の時刻と、3 つの降りる値段の違い',n,show[:4])
