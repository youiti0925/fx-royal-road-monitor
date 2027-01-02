"""実験。観測専用。設計(AI)の別計算: 5分足の押し安値・戻り高値を、1分足の生の並びから自分で作り直して K14 と比べる。勝ち負けは計算しない。
python -B check_k14_by_designer.py データの場所"""
import re, sys, csv
from pathlib import Path
import numpy as np, pandas as pd
R=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(R/'v7_reading/code')]
import test_read, read
m1,c=test_read.load(sys.argv[1]); d=read.prep(c)
O,H,L,C=d.arr['M1']; E=d.end['M1']; o5,h5,l5,c5=d.arr['M5']; e5=d.end['M5']
rows=[r for r in csv.DictReader(l for l in open(R/'v7_items/tables/items_131.csv') if not l.startswith('#'))]
ok=bad=0
for r in rows:
    T=np.datetime64(r['time_utc'],'ns'); s=1 if r['side'] in('買い','buy','long','1') else -1
    n=int(np.searchsorted(e5,T,'right')); a=max(0,n-505); hi=(h5 if s>0 else -l5)[a:n]; lo=(l5 if s>0 else -h5)[a:n]; cl=s*c5[a:n]; e=e5[a:n]
    def first(j):                       # その足の中で (山の1分, 谷の1分)
        x=np.searchsorted(E,e[j]-np.timedelta64(5,'m'),'right'); z=np.searchsorted(E,e[j],'right')
        if z-x<2: return None
        A=(H if s>0 else -L)[x:z]; B=(L if s>0 else -H)[x:z]; return A.argmax(),B.argmin()
    w=read.WING['M5']; m=len(hi)
    P=[j for j in range(w,m-w) if all(hi[j]>=hi[j-k] and hi[j]>=hi[j+k] for k in range(1,w+1))]
    if P and m-1-P[-1]>=2 and cl[-1]>hi[P[-1]]+1e-9: p,t=P[-1],m-1
    else:
        q=[(P[i-1],P[i]) for i in range(len(P)-1,0,-1) if hi[P[i]]>hi[P[i-1]]+1e-9 and P[i]-P[i-1]>=2]
        p,t=q[0] if q else (None,None)
    if p is None: px=None; ans='分からない'
    else:
        J=list(range(p+1,t)); f=first(p); g=first(t)
        if f and f[1]>f[0]: J.append(p)
        if g and g[1]<g[0]: J.append(t)
        j=min(J,key=lambda k:lo[k]); px=s*lo[j]; ans='×' if (cl[t+1:]<lo[j]-1e-9).any() else '○'
    g=re.search(r'(\d+\.\d+)',r['K14_why']); gp=float(g[1]) if g else None
    if ans==r['K14'] and (px is None or gp is None or abs(px-gp)<.0006): ok+=1
    else: bad+=1; print(r['id'],r['side'],'表',r['K14'],gp,'私',ans,px)
print('合う',ok,'違う',bad)
