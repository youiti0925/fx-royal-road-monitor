"""実験。観測専用 / READY通知不可 / 売買未使用。BN の名前・同じ抜けのまとめ・持っている間 を、係のコードを使わずに作り直して照らす。
持っている間は royal_engine_by_designer の sim を時刻だけに使う。出た理由(勝ち負け)は捨てて、出さない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import Engine
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False)
E=R('step_bn_events.csv.gz');N=R('step_bn_names.csv.gz');T=R('step_bl_tri.csv.gz').set_index('id')
TOL=float(sys.argv[1]) if len(sys.argv)>1 else 0.
G=Engine();five=G.e;per={'M5':5,'M15':15,'M30':30,'H1':60,'H4':240}
def atr5(t):return G.atr[np.searchsorted(five,np.datetime64(t,'ns'),'right')-1]
# 名前
m=pd.DataFrame({'t':G.t,'h':G.p['BidHigh'],'l':G.p['BidLow']});raw=pd.Series(pd.NA,index=N.index);bad=0
for r in N.itertuples():
    x=T.loc[r.id];u=(x.upper_b_px-x.upper_a_px)*100;w=(x.lower_b_px-x.lower_a_px)*100;f=r.flat_limit_pips
    d=lambda v:'平ら' if abs(v)<=f+TOL else '上がる' if v>0 else '下がる'
    a,b=d(u),d(w);nm={('平ら','上がる'):'上昇三角',('下がる','平ら'):'下降三角',('下がる','上がる'):'対称三角',('上がる','上がる'):'上昇くさび',('下がる','下がる'):'下降くさび'}.get((a,b),'その他')
    bad+=nm!=r.name_b
print('名前の違い',bad,'/',len(N))
# まとめ 30 分
rank={k:-v for k,v in per.items()};rank.update(D1=-1440,W1=-10080)
tf=E.line_tf.map(rank);print('足の名前',E.line_tf.value_counts().to_dict())
o=E.assign(k=tf).sort_values(['t','k','brk_t','id'],kind='stable');g=[];lab={};tt=pd.to_datetime(o.t).values
for r,t in zip(o.itertuples(),tt):
    c=[q for q in reversed(g) if q[1]==r.side and t-q[0]<=np.timedelta64(30,'m') and abs(q[2]-r.line_px)<=.25*atr5(t)+1e-6] if g else []
    if len(g)>400:g=g[-200:]
    if c:lab[r.id]=min(reversed(c),key=lambda q:abs(q[2]-r.line_px))[3]
    else:g.append((t,r.side,r.line_px,r.id));lab[r.id]=r.id
first=o.drop_duplicates('event_id').set_index('event_id').id;print('まとめの違い',sum(lab[i]!=first[v] for i,v in zip(E.id,E.event_id)),'/',len(E),'組',len(set(lab.values())))
# 持っている間
p=R('step_bj_pre.csv.gz').set_index('id');e2=R('step_bj_e2.csv.gz').set_index('id');t10=R('step_ba5_t10.csv.gz').set_index('id').t10_px
when=[(e2.e2_t.get(i) if isinstance(e2.e2_t.get(i),str) else t) for i,t in zip(E.id,E.t)]
q=E.assign(w=pd.to_datetime(when),k=tf).sort_values(['w','k','brk_t','id'],kind='stable');hold={1:None,-1:None};H={};op=0
for r in q.itertuples():
    s=1 if r.side=='買い' else -1;t=np.datetime64(r.w,'ns');h=hold[s] is not None and hold[s]>t;H[r.id]='○' if h else '×'
    if h or r.src!='行' or not np.isfinite(e2.e2_px.get(r.id,np.nan)):continue
    px,st,tp=e2.e2_px[r.id],p.stop_s6[r.id],t10[r.id]
    a,b=round(100*s*(px-st),1),round(100*s*(tp-px),1)
    if not(a>0 and b/a>=2-1e-9):continue
    x=G.sim(s,int(np.searchsorted(G.t,t)),st,tp);hold[s]=G.t[x[1]]+np.timedelta64(1,'m') if x[0]!='まだ' else np.datetime64('2100-01-01');op+=1
d=[i for i,v in zip(E.id,E.held_same_side) if H[i]!=v];print('持っている間の違い',len(d),d[:8],'実際に建つ回数(線の場面だけ)',op)
