"""実験。観測専用 / READY通知不可 / 売買未使用。BA3(s6)・BB3・BF4 を、係のコードを使わずに確かめる(勝ち負けは無い)。"""
import pandas as pd, numpy as np, glob
D='research_pdca/v7_scenes/tables/'
a=pd.concat([pd.read_csv(D+f'step_ba3_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True)
b=pd.read_csv(D+'step_bb3_rows.csv.gz',comment='#',low_memory=False);f=pd.read_csv(D+'step_bf4_table.csv.gz',comment='#',low_memory=False)
t=a.merge(b[['id','time_utc','side']],on='id');print('行',len(a),len(b),len(f),'同じid',len(t))
m=pd.concat([pd.read_csv(x) for x in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')+glob.glob('data/ohlc/fxcm_m1_gapfill/USDJPY_m1_202[1234]*.csv.gz'))]);c=m.columns[0]
m[c]=pd.to_datetime(m[c],utc=True,format='%m/%d/%Y %H:%M:%S.%f');m=m[m[c]<'2024-02-01'];m=m.drop_duplicates(c).sort_values(c).set_index(c)
g=lambda w:[q for q in m.columns if q.lower() in(f'bid{w}',f'bid_{w}',f'bid_{w[0]}',w)][0]
M=m.groupby(m.index.floor('5min')).agg(h=(g('high'),'max'),l=(g('low'),'min'))
ix=M.index
def piv(x,sg):  # 左右2本
    x=x*sg;r=np.zeros(len(x),bool)
    x=np.round(x,3);r[2:-2]=(x[2:-2]<=x[1:-3])&(x[2:-2]<=x[:-4])&(x[2:-2]<=x[3:-1])&(x[2:-2]<=x[4:]);return r
P={'買い':(M.l.values,piv(M.l.values,1),1),'売り':(M.h.values,piv(M.h.values,-1),-1)}
Q={k:np.flatnonzero(z[1]) for k,z in P.items()}
same=dif=none=0;ex=[]
for r in t.itertuples():
    if r.s6_ok!='置ける':none+=1;continue
    v,p,s=P[r.side];T=pd.Timestamp(r.time_utc,tz='UTC')
    ent=r.s6_px+s*r.s6_pips/100;line=ent-s*r.entry_from_line_pips/100
    e=ix.searchsorted(T)-1 # 返した足
    best=None;q=Q[r.side];k=np.searchsorted(q,e-2,'right')
    w=q[max(0,k-400):k][::-1];h=np.flatnonzero(s*(line-v[w])>0)
    if len(h):best=v[w[h[0]]]
    if best is not None and abs(best-r.s6_swing_px)<.0015:same+=1
    else:
        dif+=1;ex.append((r.id,r.type if 'type' in t else '',r.time_utc,r.s6_swing_t,r.s6_swing_px,best))
print('s6 の山谷:同じ',same,'違う',dif,'置けない',none,ex[:6]);X=pd.DataFrame(ex);print('違う行の型',X[1].value_counts().to_dict(),'全部の型',t['type'].value_counts().to_dict() if 'type' in t else list(t.columns)[:40])
for x in('s5','s6','s6b'):
    if x+'_pips' in a:
        rr=a.t7_pips/a[x+'_pips'];ok=a[x+'_pips'].notna();print(x,'倍率の違い',int(((rr-a[f'rr_{x}_t7']).abs()>.02)[ok].sum()),'2倍以上',int((rr>=2).sum()),'表の○',int((a[f'K56_{x}_t7']=='○').sum()))
k=f[f.K34=='○'];print('K34○',len(k),'close05',int((k.k34_mid_close_atr>=.5).sum()),int((f.K34_close05=='○').sum()),'マイナス',int((k.k34_mid_close_atr<0).sum()))
for x in('wick00','wick05','wick10','body'):print(x,b['k24_reject2_'+x].value_counts().to_dict())
print('0.5⊂0',int(((b.k24_reject2_wick05=='○')&(b.k24_reject2_wick00!='○')).sum()),'深さの列が空',int(b.k43_depth_atr_movepre_m5.isna().sum()),b.k43_returns_ok.value_counts().to_dict())
I=pd.concat([pd.read_csv(D+'items45_halfyear.csv.gz',comment='#',low_memory=False),pd.read_csv(D+'items45_2y_extra.csv',comment='#',low_memory=False)]);u=[q for q in I.columns if not q.startswith('K') and I[q].nunique()<12]
Z=I[I.id.isin(X[0])]
for q in u:print('違う行',q,Z[q].value_counts().to_dict(),'| 全部',I[q].value_counts().to_dict())
