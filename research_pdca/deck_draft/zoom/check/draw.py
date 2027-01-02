"""点検役の絵。自前の足で、判断の足までだけ描く。種 777。主4、小さい版2、継続2。"""
import random; import check as C, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
rng=random.Random(777); jobs=[]
for n,k in (('entries_main.csv',4),('entries_small.csv',2),('entries_continuation.csv',2)):
    d=pd.read_csv(C.T/n); jobs+=[(n,i,d.loc[i]) for i in rng.sample(range(len(d)),k)]
def cd(ax,g):
    x=np.arange(len(g)); col=np.where(g.c>=g.o,'g','r'); ax.vlines(x,g.l,g.h,colors=col,lw=.8); ax.bar(x,np.maximum(abs(g.c-g.o),.0005),bottom=np.minimum(g.o,g.c),color=col,width=.7)
for q,(n,i,r) in enumerate(jobs,1):
    H,L=r.ladder.split('>'); T=pd.Timestamp(r.time); hg=C.get(H); hg=hg[hg.end<=T]; g=C.get(L).iloc[:int(r.i)+1]; s=1 if r.side=='long' else -1
    st=C.dow(hg)[-90:]; h2=hg.iloc[-90:]
    f,(a,b)=plt.subplots(2,1,figsize=(14,10)); cd(a,h2)
    a.scatter(range(len(h2)),[h2.l.min()]*len(h2),c=np.where(st>0,'b','orange'),s=8)
    tx=hg.index.searchsorted(C.get(L).index[int(r.top_i)],side='right')-1-(len(hg)-len(h2)); a.plot(tx,r.top_price,'k*',ms=12)
    a.set_title(f'{H} up to last closed bar; bottom dots: blue=up orange=down; star=pullback start')
    P={k[2:]:int(r[k]) for k in r.index if k.startswith('p_') and r[k]==r[k]}
    z=max(0,min(int(r.top_i),P['A'])-10); z=max(z,len(g)-260); gg=g.iloc[z:]; cd(b,gg)
    for k,j in P.items():
        lowp=k in('A','Hd','R','B1') if n!='entries_continuation.csv' else k in('B1','R')
        y=(g.l if (lowp==(s>0)) else g.h).iloc[j]; b.annotate(k,(j-z,y),xytext=(0,-18 if lowp==(s>0) else 18),textcoords='offset points',ha='center',color='b',arrowprops=dict(arrowstyle='-'))
    up=g.h if s>0 else g.l
    p,w=(P['N'],P['N2']) if r.pattern=='IHS' else ((P['A'],P['N']) if r.pattern in('FLAG','TRI') else (P['N'],P['N']))
    sl=0 if p==w else (up.iloc[w]-up.iloc[p])/(w-p); xs=np.array([p,int(r.i)]); b.plot(xs-z,up.iloc[p]+sl*(xs-p),'b--')
    e=len(gg)-1; b.plot(e,r.entry,'ko'); b.axvline(r.break_i-z,color='b',alpha=.2,lw=5)
    for v,c,t in((r.stop,'r','stop'),(r.target_height,'g',f'A 1:{r.rr_height}'),(r.target_near,'purple',f'B 1:{r.rr_near}'),(r.top_price,'k','pullback start')):
        if v==v: b.hlines(v,e-3,e+12,color=c); b.text(e+12,v,t,color=c)
    b.set_title(f'{q} {n} row{i} {r.ladder} {r.side} entry{r.etype} {r.pattern} {r.time}'); f.tight_layout(); f.savefig(C.O/f'c{q}.png',dpi=70); plt.close(f); print(q,n,i,r.time)
