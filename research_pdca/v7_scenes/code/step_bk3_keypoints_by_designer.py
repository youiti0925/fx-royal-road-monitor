"""実験。観測専用 / READY通知不可 / 売買未使用。M709 の見本 2。場面の意味がある 4 点だけを合わせる。
A=線を抜けた波の始まり、B=抜けた後の一番遠い所、C=線へ戻った所、D=今。A→B→C→D の 3 本の波の 位置・大きさ・角度・長さ を比べる。
A より前と、途中の細かい揺れは比べない。後の足は使わない。勝ち負けは出さない。数字は AI の仮。"""
import sys; sys.path.insert(0,'research_pdca/v7_scenes/code')
import step_bk2_skeleton_by_designer as S
import numpy as np, pandas as pd, matplotlib.pyplot as plt
I=S.I;T=S.T;L=3
def keys(r):
    P,u=S.skeleton(r);x=np.array([p[0] for p in P]);y=(np.array([p[1] for p in P])-r.s*r.rep_line_px)/u
    w=[i for i in range(len(y)-2) if y[i]<-1 and y[i+1]>1]       # 物差し 1 本分より反対側から、1 本分より先へ抜けた波
    if not w:return None
    a=w[-1];b=a+1+int(np.argmax(y[a+1:-1]));
    if b>=len(y)-1:return None
    C=b+1+int(np.argmin(y[b+1:]))
    k=[a,b,C,len(y)-1]
    if C==len(y)-1:return None                                     # まだ戻りの途中
    return x[k],y[k],u
K=[keys(r) for r in I.itertuples()];ok=np.array([k is not None for k in K])
def feat(k):
    x,y,_=k;dy,dx=np.diff(y),np.maximum(np.diff(x),1);q=lambda v:np.sign(v)*np.sqrt(abs(v))
    return np.r_[q(y[1:]),q(dy),np.arctan(dy/dx)*180/np.pi,np.log2(dx)]
X=np.array([feat(k) if k else np.full(12,np.nan) for k in K]);W=np.array([.3,.35,.35])
parts=lambda A,b:np.stack([np.sqrt((((A-b)[:,k*L:(k+1)*L])**2*W).sum(1)) for k in range(4)],1)
g=np.where(ok)[0];rng=np.random.default_rng(1);base=parts(X[rng.choice(g,20000)],X[rng.choice(g,20000)]).mean(0);PW=np.array([.3,.25,.3,.15])
def score(q):s=100*(1-parts(X,X[q])/base);return s@PW,s
def near(q,n):
    v,s=score(q);P=[]
    for j in np.argsort(-np.nan_to_num(v,nan=-1e9)):
        if ok[j] and T[j]<T[q]-np.timedelta64(24,'h') and all(abs(T[j]-T[z])>=np.timedelta64(24,'h') for z in P):P.append(j)
        if len(P)>=n:break
    return P,v,s
def draw(ax,k,head):
    r=I.loc[k];x,y,u=K[k];B=S.B
    for i in range(max(x[0]-15,0),r.e+1):
        o,c=B.o.iat[i],S.c[i];col='#e9b3ad' if c>=o else '#b3c3e6';ax.plot([i,i],[S.l[i],S.h[i]],color=col,lw=.8);ax.plot([i,i],[o,c],color=col,lw=2.2)
    v=r.rep_line_px+r.s*y*u;ax.plot(x,v,color='#111',lw=2.2,marker='o',ms=5);ax.axhline(r.rep_line_px,color='#b8860b',lw=1.6);ax.set_xticks([]);ax.tick_params(axis='y',labelsize=8);ax.margins(y=.12)
    for n,a,z in zip('ABCD',x,v):ax.annotate(n,(a,z),xytext=(6,6),textcoords='offset points',fontsize=12,color='#c00',weight='bold')
    ax.set_title(f"{head}\n{r.id} {r.side} {(r.t+pd.Timedelta('9h')).strftime('%Y-%m-%d %H:%M')}  {x[-1]-x[0]} 本",fontsize=10.5,loc='left')
if __name__=='__main__':
    print('4 点が取れた場面',ok.sum(),'/',len(I),'A から今までの本数',np.percentile([k[0][-1]-k[0][0] for k in K if k],[10,50,90]))
    q=int(np.where(I.id=='X4987')[0][0]);N,v,s=near(q,4);low=[j for j in np.where(ok&(T<T[q]))[0] if abs(v[j]-20)<.3][0]
    fig,ax=plt.subplots(2,3,figsize=(15,8.8),dpi=100);ax=ax.ravel();draw(ax[0],q,'今の場面  A抜ける前 B一番遠い所 C線へ戻った D今')
    for z,j in zip(ax[1:],N+[low]):draw(z,j,('(比べる用)低い物 ' if j==low else '似ている度合い ')+f'{v[j]:.0f}%  '+' '.join(f'{n}{a:.0f}' for n,a in zip(['位置','大きさ','角度','長さ'],s[j])))
    fig.suptitle('見本・実験・観測専用・入ってよいではない  大事な 4 点だけで探した似た場面。金の線=抜けて戻った線、後の足は描いていない。勝ち負けはまだ数えていない',fontsize=11,x=.01,ha='left')
    fig.tight_layout(rect=(0,0,1,.96));fig.savefig('docs/research/v7_scenes/step_bk/BK3_keypoints.png');print([(I.id[j],round(float(v[j]),1)) for j in N+[low]])
    qs=rng.choice(np.where(ok&(I.t>=pd.Timestamp('2023-02-01')).values)[0],200,replace=False);day=T.astype('datetime64[D]');R=[]
    for z in qs:
        a,_=score(z);m=T<T[z]-np.timedelta64(24,'h');R.append([len(np.unique(day[m&(a>=t)])) for t in(90,80,70,60,50)])
    R=np.array(R);print('違う日で似た場面の数 90/80/70/60/50% まん中',np.median(R,0),'30日以上ある割合',(R>=30).mean(0).round(2))
