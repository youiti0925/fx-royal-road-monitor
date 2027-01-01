"""実験。観測専用 / READY通知不可 / 売買未使用。BN 3 回目の「この三角の線」の列を 5 分足から作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False)
o=R('step_bn3_own.csv.gz');t=R('step_bl_tri.csv.gz');q=o.merge(t[[c for c in t.columns if c=='id' or c not in o.columns]],on='id');m,_=load();m=m.set_index('t')
def tf(f):
    g=m.resample(f,label='right',closed='left').agg({'BidOpen':'first','BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();g.columns=list('ohlc');p=g.c.shift().fillna(g.c)
    g['atr']=np.maximum(g.h-g.l,np.maximum((g.h-p).abs(),(g.l-p).abs())).ewm(alpha=1/14,adjust=False).mean();return g
F={'M5':tf('5min'),'M15':tf('15min')};g=F['M5'];x5=g.index.values;T=lambda s:np.datetime64(s,'ns');a=[];k=[]
for r in q.itertuples():
    G=F[r.tf];x=G.index.values;i=lambda s:np.searchsorted(x,T(s));s=1 if r.c_side=='上' else -1;A,B=(('upper_a','upper_b') if s>0 else ('lower_a','lower_b'));ia,ib=i(getattr(r,A+'_t')),i(getattr(r,B+'_t'));pa,pb=getattr(r,A+'_px'),getattr(r,B+'_px')
    j=i(r.c_break_t);L=pa+(pb-pa)/(ib-ia)*(j-ia);e=np.searchsorted(x5,T(r.c_break_t));p=100*s*(g.c.values[e]-L);a.append((p,p/100/g.atr.values[e]))
    # 確かめた時:0.3ATR 以上外で閉じた足の次の足も同じ向きに進んで閉じる。線は線の足の番号で延ばす
    hit=None
    st=None
    for n in range(e-(2 if r.tf=='M15' else 0),e+49):
        if n>=len(x5):break
        jj=np.searchsorted(x,x5[n],'left');Ln=pa+(pb-pa)/(ib-ia)*(jj-ia);d=s*(g.c.values[n]-Ln)
        if st is not None and s*(g.c.values[n]-g.c.values[st])>0 and d>0:hit=x5[n];break
        st=n if d>=.3*g.atr.values[n]-1e-9 else None
    k.append(hit)
q['p']=[v[0] for v in a];q['r']=[v[1] for v in a];print('線からの幅 違い>0.11pips',int(((q.p-q.K25_own_pips).abs()>.11).sum()),'ATR倍率',int(((q.r-q.K25_own_atr5).abs()>.011).sum()),'/',len(q))
c=pd.Series([pd.NaT if v is None else pd.Timestamp(v) for v in k]);y=pd.to_datetime(q.k28_t);print('確かめた時刻 一致',int(((c==y)|(c.isna()&y.isna())).sum()),'私だけ',int((c.notna()&y.isna()).sum()),'係だけ',int((c.isna()&y.notna()).sum()),'時刻違い',int((c.notna()&y.notna()&(c!=y)).sum()));q['my']=c
print(q[((c!=y)&~(c.isna()&y.isna()))][['id','tf','c_break_t','my','k28_t','k28_kind']].head(10).to_string());print(q.k28_kind.value_counts().to_dict())
