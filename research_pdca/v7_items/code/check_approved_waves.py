import sys; sys.path[:0]=['/home/user/fx-royal-road-monitor/research_pdca/v7_reading/code']
import numpy as np, pandas as pd, test_read, read, collections
m1,c=test_read.load(sys.argv[1]); d=read.prep(c); o,h,l,cl=d.arr['H4']; S,G=read.flow_series(d,'H4'); held=read.h4_held(d)
def wave(T,LB=250):
    n=d.n_at('H4',T); i=n-1; st=int(S[i])
    if st==0: return None
    far=(h if st>0 else l); near=(l if st>0 else h)
    # 端: 今の向きに切り替わった始点 org から今まで
    org=int(G[i]); e=org+int(np.argmax(st*far[org:n])); a=max(0,e-LB+1); s=a+int(np.argmin(st*near[a:e+1]))
    F,P=far[e],near[s]; dp=near[e+1:n]; pb=(st*dp).min()*st if len(dp) else cl[e]
    return dict(dir=st,start=round(float(P),3),st_t=str(d.end['H4'][s])[:16],end=round(float(F),3),en_t=str(d.end['H4'][e])[:16],bars=e-s,edge=s==a,depth=round(float(st*(F-pb)/(st*(F-P))),3))
W=pd.read_csv('research_pdca/triple2_draft/round2/waves.csv').iloc[:5]
for _,r in W.iterrows(): print(r.file,r.direction,r.start,r.end,'|',wave(np.datetime64(pd.Timestamp(r.decision_close_utc),'ns')))
print('M167 B=129.64→137.77 |',wave(np.datetime64('2023-05-03T16:55','ns')))
print('M450 2022-11-24 15:00 |',wave(np.datetime64('2022-11-24T06:00','ns')))
B=pd.read_csv('research_pdca/v6_three_ways/tables/breaks.csv',comment='#'); k=collections.Counter(); D=collections.Counter()
for t,sg in zip(B.break_time_utc,B.sg):
    T=np.datetime64(pd.Timestamp(t).tz_localize(None),'ns'); w=wave(T); hd=int(held[0][d.n_at('H4',T)-1])
    k['逆' if w['dir']!=sg else '61.8%より深い' if w['depth']>.618 else '帯に届いた' if w['depth']>=.5 else '届いていない']+=1; D[(w['dir'],hd)]+=1
print(dict(k),'(波の向き,保つ向き)',dict(D))
