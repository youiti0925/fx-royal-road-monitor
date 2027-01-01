"""実験。観測専用 / READY通知不可 / 売買未使用。4 点(BK4)で似ている度合いを出す。線の場面は 3 本の波、三角は A→B だけで比べ、混ぜない。
数え方は step_bk3_keypoints_by_designer.py と同じ。後の足と勝ち負けは使わない。重みと 0% の基準は AI の仮。"""
import numpy as np,pandas as pd
d=pd.read_csv('research_pdca/v7_scenes/tables/step_bk4_points.csv.gz',comment='#',low_memory=False);t=pd.to_datetime(d['T']).values;day=t.astype('datetime64[D]')
q=lambda v:np.sign(v)*np.sqrt(abs(v));lg=lambda v:np.log2(np.maximum(v,1))
P={'位置':['B_pos','C_pos','D_pos'],'大きさ':['AB_size','BC_size','CD_size'],'角度':['AB_angle','BC_angle','CD_angle'],'長さ':['AB_bars','BC_bars','CD_bars']};F={'位置':q,'大きさ':q,'角度':lambda v:v,'長さ':lg}
def group(rows,legs,W,seed=1):
    X={n:np.stack([F[n](d[c].values[rows]) for c in C[:legs]],1) for n,C in P.items()};W=np.array(W)/sum(W);rg=np.random.default_rng(seed);a,b=rg.integers(0,len(rows),(2,20000))
    dist=lambda A,B:np.sqrt(((A-B)**2*W).sum(1));base={n:dist(x[a],x[b]).mean() for n,x in X.items()};PW=dict(位置=.3,大きさ=.25,角度=.3,長さ=.15)
    return lambda i:sum(PW[n]*100*(1-dist(X[n],X[n][i])/base[n]) for n in X)
tri=(d.src=='三角').values if (d.src=='三角').any() else d.id.str.startswith('BL').values
G={'線':(np.where(~tri)[0],3,[.3,.35,.35]),'三角':(np.where(tri)[0],1,[1])}
if __name__=='__main__':
    for n,(r,l,w) in G.items():
        f=group(r,l,w);T,Dy=t[r],day[r];rg=np.random.default_rng(1);z=rg.choice(np.where(T>=np.datetime64('2023-02-01'))[0],min(200,(T>=np.datetime64('2023-02-01')).sum()),replace=False);R=[]
        for i in z:
            v=f(i);m=T<T[i]-np.timedelta64(24,'h');R.append([len(np.unique(Dy[m&(v>=k)])) for k in(80,70,60,50)])
        R=np.array(R);print(n,len(r),'違う日で似た過去の場面 80/70/60/50% まん中',np.median(R,0),'30日以上',(R>=30).mean(0).round(2),'自分との度合い',round(float(f(0)[0]),1))
