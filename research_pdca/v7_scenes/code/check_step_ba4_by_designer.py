"""実験。観測専用 / READY通知不可 / 売買未使用。損切り s7 を係のコードを使わずに 1 分足から作り直し(水平と首)、利確 t10(t9 と、手前の日足・週足の壁の近い方)の列を作る。勝ち負けは無い。"""
import pandas as pd, numpy as np, glob, sys
sys.path.insert(0,'scripts')
import picture_gate
D='research_pdca/v7_scenes/tables/';P='USDJPY_m1_202[1234]*.csv.gz'
rd=lambda s:pd.concat([pd.read_csv(D+f'{s}_{n}.csv.gz',comment='#',low_memory=False) for n in('halfyear','2y_extra')])
I=pd.concat([pd.read_csv(D+f,comment='#',low_memory=False,usecols=['id','rep_line_px']) for f in('items45_halfyear.csv.gz','items45_2y_extra.csv')])
d=rd('step_ba')[['id','time_utc','side','tf','entry','rep_type']].merge(rd('step_ba2')[['id','break_t','s5_px','s5_ok','K10s_wall_px','K10s_wall_src']],on='id').merge(rd('step_ba3')[['id','s6_px','s6_ok','s6b_px','s6b_ok']],on='id').merge(rd('step_ba4'),on='id').merge(I,on='id')
L=[]
for x in sorted(glob.glob('data/ohlc/fxcm_m1/'+P)):
    m=pd.read_csv(x,usecols=['DateTime','BidHigh','BidLow','BidClose']);m['t']=pd.to_datetime(m.DateTime,format='%m/%d/%Y %H:%M:%S.%f');L.append(m[m.t<'2024-02-01'])
m=pd.concat(L).drop_duplicates('t').sort_values('t').set_index('t');m=m[m.index>='2022-02-11']
g=m.groupby(m.index.floor('5min'));B=pd.DataFrame(dict(h=g.BidHigh.max(),l=g.BidLow.min(),c=g.BidClose.last()));E=B.index+pd.Timedelta(minutes=5)
h,l,c=(B[k].values for k in'hlc')
n=bad=0;ex=[]
for r in d[d.rep_type!=1].itertuples():
    s=1 if r.side=='買い' else -1;v=float(r.rep_line_px);e=E.searchsorted(pd.Timestamp(r.break_t))
    u=s*(c[:e]-v)<-1e-9;w=np.flatnonzero(u);n+=1;px=None
    if len(w):
        gaps=np.flatnonzero(np.diff(w)>3);a=w[0] if not len(gaps) else w[gaps[-1]+1];z=w[-1]
        px=round((l[a:z+1].min() if s>0 else h[a:z+1].max())-s*.01,3)
    q=None if pd.isna(r.s7_px) else float(r.s7_px)
    if (px is None)!=(q is None) or (px is not None and abs(px-q)>1e-6):
        bad+=1
        if len(ex)<8:ex.append((r.id,r.rep_type,px,q,r.s7_bars))
print('s7 水平・首を作り直した行',n,'違い',bad,ex)
out=[]
for r in d.itertuples():
    s=1 if r.side=='買い' else -1;o=dict(id=r.id);t=r.t9_px;src=r.t9_src;W=r.K10s_wall_px
    if r.K10s_wall_src!='1円のキリ番' and pd.notna(W) and s*(W-r.entry)>5e-4 and (pd.isna(t) or s*(t-W)>0):t,src=W,r.K10s_wall_src
    o.update(t10_px=t,t10_src=src,t10_pips=round(100*s*(t-r.entry),1) if pd.notna(t) else '')
    for k in('s5','s6','s6b','s7'):
        sp=getattr(r,k+'_px');ok=getattr(r,k+'_ok')=='置ける'
        if not ok or pd.isna(t):o[f'K56_{k}_t10'],o[f'rr_{k}_t10']='置けない',''
        else:
            a,_,_,q=picture_gate.check(s,r.entry,float(sp),float(t));o[f'K56_{k}_t10'],o[f'rr_{k}_t10']='○' if a else '×',round(q,2)
    out.append(o)
o=pd.DataFrame(out);o.to_csv(D+'step_ba5_t10.csv.gz',index=False)
z=o.merge(d[['id','t9_px']+[f'K56_{k}_t9' for k in('s5','s6','s6b','s7')]],on='id')
print('t10 が t9 と違う行',int((z.t10_px-z.t9_px).abs().gt(1e-6).sum()),'幅のまん中',pd.to_numeric(o.t10_pips).median())
for k in('s5','s6','s6b','s7'):print(k,'2倍以上 t9',(z[f'K56_{k}_t9']=='○').sum(),'t10',(z[f'K56_{k}_t10']=='○').sum())
print(o[o.id.isin(['X3236','R1442','R0342','R1034'])].to_string())
