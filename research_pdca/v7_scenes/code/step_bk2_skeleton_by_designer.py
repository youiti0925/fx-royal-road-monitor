"""実験。観測専用 / READY通知不可 / 売買未使用。M709「別の何かの波形に変換して、角度とか」の見本。
ローソク足を「波の骨組み」(山と谷だけを結んだ線)に変換し、今から数えて最後の 5 本の波だけを比べる。途中の細かい揺れは比べない。
比べる物は 4 つ:山谷が線のどちら側にどれだけ離れているか / 波の大きさ / 波の角度 / 波の長さ。売りは上下を裏返す。新しい波ほど重く見る。
数字(折り返し 3 本分、波 5 本、重み)は AI の仮。場面より後の足は使わない。勝ち負けは出さない。"""
import sys; sys.path.insert(0,'research_pdca/v7_scenes/code')
import step_bk_similar_sample_by_designer as K
import numpy as np, pandas as pd, matplotlib.pyplot as plt
I,B,c,h,l=K.I,K.B,K.c,K.h,K.l; LEG,REV,BACK=5,3.,288
def skeleton(r):
    """-> (骨の点の足番号, 値段, 物差し)。足の高値安値で、物差しの 3 倍以上折り返した所だけを山谷にする。最後の点=今の終値"""
    a=max(0,r.e-BACK+1);u=np.median((h-l)[r.e-71:r.e+1]);H,Lo=(h,l) if r.s>0 else (-l,-h);H,Lo=H[a:r.e+1],Lo[a:r.e+1]
    hi=lo=0;d=0;P=[]
    for i in range(1,len(H)):
        if d>=0 and H[i]>=H[hi]:hi=i
        if d<=0 and Lo[i]<=Lo[lo]:lo=i
        if d>=0 and H[hi]-Lo[i]>=REV*u and i>hi:P.append((hi,H[hi]));d=-1;lo=i
        elif d<=0 and H[i]-Lo[lo]>=REV*u and i>lo:P.append((lo,Lo[lo]));d=1;hi=i
    last=(hi,H[hi]) if d>0 else (lo,Lo[lo]);n=len(H)-1
    if P and last[0]>P[-1][0]:P.append(last)
    if not P or P[-1][0]<n:P.append((n,r.s*c[r.e]))
    return [(a+i,v) for i,v in P],u
def feat(r):
    P,u=skeleton(r)
    if len(P)<LEG+1:return None
    P=P[-(LEG+1):];x=np.array([p[0] for p in P],float);y=(np.array([p[1] for p in P])-r.s*r.rep_line_px)/u
    dy,dx=np.diff(y),np.maximum(np.diff(x),1);sq=lambda v:np.sign(v)*np.sqrt(abs(v))
    return np.r_[sq(y[1:]),sq(dy),np.arctan(dy/dx)*180/np.pi,np.log2(dx)]
F=[feat(r) for r in I.itertuples()];ok0=np.array([f is not None for f in F]);X=np.array([f if f is not None else np.full(4*LEG,np.nan) for f in F])
W=np.linspace(.4,1,LEG);W/=W.sum();NAME=['線からの位置','大きさ','角度','長さ'];PW=np.array([.4,.2,.3,.1])
parts=lambda A,b:np.stack([np.sqrt((((A-b)[:,k*LEG:(k+1)*LEG])**2*W).sum(1)) for k in range(4)],1)
g=np.where(ok0)[0];rng=np.random.default_rng(1);base=parts(X[rng.choice(g,20000)],X[rng.choice(g,20000)]).mean(0)
def score(q):S=100*(1-parts(X,X[q])/base);return S@PW,S
T=I.t.values
def near(q,n):
    s,S=score(q);o=[j for j in np.argsort(-np.nan_to_num(s,nan=-1e9)) if ok0[j] and T[j]<T[q]-np.timedelta64(24,'h')];P=[]
    for j in o:
        if all(abs(T[j]-T[z])>=np.timedelta64(24,'h') for z in P):P.append(j)
        if len(P)>=n:break
    return P,s,S
def draw(ax,k,head):
    r=I.loc[k];P,u=skeleton(r);P=P[-(LEG+1):];a0=max(min(P[0][0]-6,r.e-60),0);a=np.arange(a0,r.e+1)
    for x in a:
        col='#e9b3ad' if c[x]>=B.o.iat[x] else '#b3c3e6';ax.plot([x,x],[l[x],h[x]],color=col,lw=.8);ax.plot([x,x],[B.o.iat[x],c[x]],color=col,lw=2.4)
    ax.plot([p[0] for p in P],[r.s*p[1] for p in P],color='#111',lw=2,marker='o',ms=5);ax.axhline(r.rep_line_px,color='#b8860b',lw=1.6);ax.set_xticks([]);ax.tick_params(axis='y',labelsize=8)
    ax.set_title(f"{head}\n{r.id} {r.side} {(r.t+pd.Timedelta('9h')).strftime('%Y-%m-%d %H:%M')}",fontsize=10.5,loc='left')
if __name__=='__main__':
    q=int(np.where(I.id=='X4987')[0][0]);N,s,S=near(q,4);low=[j for j in np.where(ok0&(T<T[q]))[0] if abs(s[j]-20)<.3][0]
    fig,ax=plt.subplots(2,3,figsize=(15,8.8),dpi=100);ax=ax.ravel();draw(ax[0],q,'今の場面(黒い太線=骨組みに変換した波)')
    for z,j in zip(ax[1:],N+[low]):draw(z,j,('(比べる用)低い物 ' if j==low else '似ている度合い ')+f'{s[j]:.0f}%  '+' '.join(f'{n}{v:.0f}' for n,v in zip(NAME,S[j])))
    fig.suptitle('見本・実験・観測専用・入ってよいではない  骨組みで探した似た場面。金の線=抜けて戻った線、右端=場面の時刻、後の足は描いていない。勝ち負けはまだ数えていない',fontsize=11,x=.01,ha='left')
    fig.tight_layout(rect=(0,0,1,.96));fig.savefig('docs/research/v7_scenes/step_bk/BK2_skeleton.png')
    print('骨が取れた場面',ok0.sum(),'/',len(I),[(I.id[j],round(s[j],1)) for j in N+[low]]);old=[I.id[j] for j,_ in K.near(q)[:4]];print('前の測り方の上位',old,'それの新しい度合い',[round(s[int(np.where(I.id==i)[0][0])],1) for i in old])
    qs=rng.choice(np.where(ok0&(I.t>=pd.Timestamp('2023-02-01')).values)[0],200,replace=False);day=T.astype('datetime64[D]');R=[];ov=[]
    for z in qs:
        v,_=score(z);m=T<T[z]-np.timedelta64(24,'h');R.append([len(np.unique(day[m&(v>=t)])) for t in(80,70,60,50,40)])
    R=np.array(R);print('違う日で似た場面の数 80/70/60/50/40% まん中',np.median(R,0),'30日以上ある割合',(R>=30).mean(0).round(2))
    for z in qs[:40]:ov.append(len(set(near(z,20)[0])&{j for j,_ in K.near(z)[:20]}))
    print('上位 20 のうち前の測り方と同じ物 まん中',np.median(ov))
