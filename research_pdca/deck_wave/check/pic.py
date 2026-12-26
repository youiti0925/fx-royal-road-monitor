from my import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; plt.rcParams['font.family']='WenQuanYi Zen Hei'
E=pd.read_pickle('tmp_E.pkl'); E=E[E.method.isin(['reversal','cont','line_htf'])].sort_values(['T','ladder','method']); m=load(); F={k:frame(m,k) for k in('H4','H1','M15','M5')}
a=E[E.ladder=='H4>M15'].drop_duplicates(['side','time']).sample(6,random_state=909); b=E[E.ladder.isin(['H1>M5','M15>M5'])].drop_duplicates(['side','time']).sample(4,random_state=909)
def bars(ax,b,lo,hi):
    for i in range(lo,hi+1):
        k='#2a9d62' if b.c[i]>=b.o[i] else '#d1495b'; ax.plot([i,i],[b.l[i],b.h[i]],color=k,lw=.8); ax.plot([i,i],[b.o[i],b.c[i]+1e-4],color=k,lw=3.2 if hi-lo<130 else 1.6)
for n,(_,r) in enumerate(pd.concat([a,b]).iterrows(),1):
    ht,lt=r.ladder.split('>'); H,L=F[ht],F[lt]; e,top=int(r.i),int(r.top_i); j=int(np.searchsorted(H.end,L.end[e],side='right'))-1; s=1 if r.side=='long' else -1
    fig,ax=plt.subplots(3,1,figsize=(13,14)); bars(ax[0],H,max(0,j-110),j); bars(ax[1],L,max(0,min(top-20,e-60)),e)
    P={k[2:]:int(r[k]) for k in r.index if k.startswith('p_') and r[k]==r[k]}; lo=min(list(P.values())+[e-40])-15; bars(ax[2],L,lo,e)
    for x in ax:
        for v,q in((r.entry,'k'),(r.stop,'r'),(r.target,'b')): 
            if not(x is ax[2] and v==r.target): x.axhline(v,color=q,lw=1)
    for x in ax[1:]:
        if r.line==r.line and r.method=='line_htf': x.axhline(r.line,color='orange',ls='--')
        for k,i in P.items():
            hiq=(k[0]=='N' or (r.method=='cont' and k=='A'))==(s>0); x.annotate(k,(i,L.h[i] if hiq else L.l[i]),ha='center',va='bottom' if hiq else 'top')
        x.plot(e,r.entry,'ko',ms=5)
        if P and r.pattern!='DB':
            u,w=(P['N'],P['N2']) if r.pattern=='IHS' else (P['A'],P['N']); y=L.h if s>0 else L.l; g=(y[w]-y[u])/(w-u); x.plot([u,e],[y[u],y[u]+g*(e-u)],color='orange')
        elif P: x.plot([P['A'],e],[r.line]*2,color='orange')
    fig.suptitle(f"{n} {r.ladder} {r.method} {r.pattern} {r.etype} {r.side} {r.time} rr {r.rr_top} near {r.rr_near} height {r.rr_height} stop {r.stop_pips} dirD {r.dir_D} above_low {r.bottom_above_low} notswing {r.r_not_swing}",fontsize=10); fig.tight_layout(); fig.savefig(f'v{n}.png',dpi=70); plt.close(fig)
    print(n,r.ladder,r.method,r.pattern,r.etype,r.side,r.time,r.rr_top,r.rr_near,r.rr_height)
