"""実験。観測専用 / READY通知不可 / 売買未使用。BI の列を、係のコードを使わずに作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False)
d=R('step_bi_table.csv.gz');m,_=load();m=m.set_index('t')
def tf(f):
    g=m.resample(f,label='right',closed='left').agg({'BidOpen':'first','BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();g.columns=list('ohlc');p=g.c.shift().fillna(g.c)
    g['atr']=np.maximum(g.h-g.l,np.maximum((g.h-p).abs(),(g.l-p).abs())).ewm(alpha=1/14,adjust=False).mean();return g
F={'M5':tf('5min'),'M15':tf('15min')}
s=d.side.map({'買い':1,'売り':-1}).values;t=pd.to_datetime(d.time_utc).values;brk=pd.to_datetime(d.k27_brk).values
# K27 幅の比:抜けた足の手前 N 本
for N in(10,20):
    bad=n=0
    for i in range(len(d)):
        g=F.get(d.k27_line_tf[i])
        if g is None or pd.isna(d[f'k27_squeeze_ratio_{N}'][i]):continue
        e=np.searchsorted(g.index.values,brk[i],'right')-1          # 抜けた時刻の足(まだ閉じていない上の足も含めない)
        if g.index.values[e]==brk[i]:e-=0
        else:e+=1
        h,l=g.h.values,g.l.values;a=h[e-N:e].max()-l[e-N:e].min();b=h[e-2*N:e-N].max()-l[e-2*N:e-N].min();n+=1;bad+=abs(a/b-d[f'k27_squeeze_ratio_{N}'][i])>.0021
    print(f'K27 幅の比 {N}本: 違い',bad,'/',n)
# K42 抜けた足から場面まで、入る向きの実体の最大÷その足の ATR
g=F['M5'];x=g.index.values;bad=[];k=s=s
for i in range(len(d)):
    a,b=np.searchsorted(x,brk[i]),np.searchsorted(x,t[i],'right');q=g.iloc[a:b];v=(s[i]*(q.c-q.o)/q.atr).clip(lower=0).max() if len(q) else 0
    if abs(v-d.k42_max_body_atr[i])>.011:bad.append((d.id[i],round(float(v),2),d.k42_max_body_atr[i]))
print('K42 実体の最大: 違い',len(bad),'/',len(d),bad[:5]);print('  1ATR の答えの違い',((d.k42_max_body_atr>=1)!=(d.k42_from_break_1atr=='○')).sum())
# 倍率:t7 と線の終値の形
p=R('step_bj_pre.csv.gz').set_index('id').loc[d.id];c=d.cline_px.values;print('水平線の終値で切る: 線の値段の違い',int((np.abs(c-p.e0_line_px.values)>1.1e-3)[~np.isnan(c)].sum()),'/',int((~np.isnan(c)).sum()))
# K31 B:流れの始まりから終わりまでの間に、終わりより先の値段がないか
b=pd.concat([R('step_bd_table.csv.gz')]);w=[z for z in b.columns if 'B_' in z or 'wave' in z];print(w)
H=tf('4h')
n=d.s786_note.str.extract(r'B ([\d.]+)→([\d.]+)').astype(float);n['i']=range(len(d));n=n.dropna();out=[]
for a,e,i in n.itertuples(index=False):
    i=int(i);z=np.searchsorted(H.index.values,t[i],'right');h,l=(H.h.values[:z],H.l.values[:z]);up=e>a
    ia=np.flatnonzero(np.abs((l if up else h)-a)<1.1e-3);ie=np.flatnonzero(np.abs((h if up else l)-e)<1.1e-3)
    if not len(ia) or not len(ie):out.append((d.id[i],'見つからない',0));continue
    ie=ie[-1];ia=ia[ia<=ie]
    if not len(ia):out.append((d.id[i],'見つからない',0));continue
    ia=ia[-1];over=(h[ia:ie+1].max()-e) if up else (e-l[ia:ie+1].min());out.append((d.id[i],'越えている' if over>.0011 else 'よい',over*100))
o=pd.DataFrame(out,columns=['id','w','pips']);print('K31 B の流れ',o.w.value_counts().to_dict());print(o[o.w=='越えている'].pips.describe().round(0).to_dict());o.to_csv(D+'step_bi_wave_over_by_designer.csv',index=False)
z=d.set_index('id').loc[o[o.w=='越えている'].id];print('そのうち 帯の中=○',(z.k31B_in_zone=='○').sum(),'全体の○',(d.k31B_in_zone=='○').sum(),'50%=○',(z.k31B_reach50=='○').sum(),(d.k31B_reach50=='○').sum());print(z.groupby(z.time_utc.str[:7]).size().to_dict())
