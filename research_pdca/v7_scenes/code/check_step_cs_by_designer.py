"""実験。観測専用。似ている 20 個(勢い・向き・言葉)を表から自分で作り、step_cs_near と比べる。勝ち負けは読まない。終わりの時刻は作り物(入って 6 時間後)。"""
import sys, importlib.util, numpy as np, pandas as pd
T='research_pdca/v7_scenes/tables/'
r=lambda f:pd.read_csv(T+f,comment='#',dtype=str,keep_default_na=False)
sp=importlib.util.spec_from_file_location('n','research_pdca/v7_scenes/code/step_cs_near.py'); n=importlib.util.module_from_spec(sp); sp.loader.exec_module(n)
S=n.Near(); ends=n.fake_ends()
w=r('step_cq_ways.csv.gz'); w=w[w['形']=='線'].reset_index(drop=True); wd=r('step_cs_words.csv.gz').set_index('id').words5
t=pd.to_datetime(w['入る時刻_utc']); cols=n.Q.M5C; X=w[cols].replace('','nan').astype(float).values
D=np.array([list(a+b) for a,b in zip(w.pos_str,w.slope_str)]); K=np.array([(wd[i].split(' → ') if wd[i] else ['?']*5) for i in w.id])
bad={m:0 for m in('勢い','向き','言葉')}; rule=0
newest={m:[] for m in bad}
for j in np.random.default_rng(7).choice(len(w),150,replace=False):
    ok=((t<=t[j]-pd.Timedelta('24h'))&(t+pd.Timedelta('6h')<=t[j])).values
    def top(sc,u):
        d=pd.DataFrame(dict(id=w.id,s=np.round(sc,6),t=t,day=t.dt.date))[ok&u]
        return d.sort_values(['s','t','id'],ascending=[False,False,True]).drop_duplicates('day').head(20)
    new=set(pd.DataFrame(dict(id=w.id,t=t,day=t.dt.date))[ok].sort_values('t',ascending=False).drop_duplicates('day').head(20).day)
    for m,sc,u in(('勢い',-np.abs(X-X[j]).mean(1),~np.isnan(X).any(1)),('向き',(D==D[j]).sum(1).astype(float),np.ones(len(w),bool)),('言葉',(K==K[j]).sum(1).astype(float),((w.skel_ok=='○')&(w.id.map(wd)!='')).values)):
        g=S.near(w.id[j],m,ends)
        if g is None: continue
        a=top(sc,u); bad[m]+=set(a.id)!={x for x,_ in g}; newest[m].append(len(set(a.day)&new))
        rule+=any(t[w.id==x].iloc[0]>t[j]-pd.Timedelta('24h') for x,_ in g)
print('150 場面で違う数',bad,'| 24 時間の決まり破り',rule,'| 20 日のうち、ただ新しい 20 日と同じ日の数(平均)',{k:round(float(np.mean(v)),1) for k,v in newest.items()})
