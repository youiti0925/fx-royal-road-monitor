from my import *
m=load(); F={k:frame(m,k) for k in('H4','H1','M15','M5')}; E=pd.read_pickle('tmp_E.pkl')
def prior(L,x0,up,dn,lim=4000):
    """型の最初の点より前へさかのぼり、先に up 以上 / dn 以下のどちらに着くか。上から来た='above'"""
    for u in range(x0-1,max(-1,x0-lim),-1):
        a,b=L.h[u]>=up,L.l[u]<=dn
        if a and b: return 'both'
        if a: return 'above'
        if b: return 'below'
    return 'none'
def cont(r):
    s=1 if r.side=='long' else -1; L=flip(F[r.ladder.split('>')[1]],s); x1,x2,y1,y2=(int(r[k]) for k in('p_A','p_N','p_B1','p_R')); top,e=int(r.top_i),int(r.i)
    up=(L.h[x2]-L.h[x1])/(x2-x1); dn=(L.l[y2]-L.l[y1])/(y2-y1); w=L.h[x1]-(L.l[y1]+dn*(x1-y1))
    h=max(L.h[x1],L.h[x2])-min(L.l[y1],L.l[y2])
    lo=L.l[y1]
    d1=prior(L,x1,L.h[x1]+h,min(L.l[y1],L.l[y2])-h); d0=prior(L,x1,L.h[x1]+.5*L.a[x1],lo-.0*h)
    n=y2-x1; net=L.c[x1]-L.c[max(0,x1-n)]
    pull=L.h[top]-L.l[int(r.low_i)]
    return pd.Series(dict(prior1=d1,prior0=d0,net='up' if net>0 else 'down',at_top=x1==top,h_atr=h/L.a[y2],n=n,frac=h/pull))
c=E[E.method=='cont']; c=pd.concat([c,c.apply(cont,axis=1)],axis=1)
print(c.groupby(['ladder','pattern']).size())
for lad in ('H4>M15','H1>M15','H1>M5','M15>M5'):
    q=c[c.ladder==lad]; print('\n',lad,'at_top',q.at_top.sum()); print(q.groupby(['pattern','prior1']).size().to_dict(),q.groupby(['pattern','prior0']).size().to_dict(),q.groupby(['pattern','net']).size().to_dict()); print(q[['h_atr','n','frac','rr_top']].describe().loc[['min','25%','50%','75%','max']].round(3).to_string())
# しぼる前(利益2倍なし)で型の始まりが押しの始まりの物
for k in('H4','H1'):
    d=pd.read_pickle(f'tmp_raw_{k}.pkl'); d=d[d.method=='cont']; d=pd.concat([d,d.apply(cont,axis=1)],axis=1); g=(d.news==0)&(d.fall==0)&(d.band==0)&(d.pull_over==0)
    print('raw',k,len(d),d.groupby(['pattern','at_top','prior1']).size().to_dict(),'\n rr>=2&gates',d[g&(d.rr_top>=2)].groupby(['pattern','at_top','prior1']).size().to_dict(),'\n gates only',d[g].groupby(['pattern','at_top','prior1']).size().to_dict())
def rev(r):
    s=1 if r.side=='long' else -1; L=flip(F[r.ladder.split('>')[1]],s); P={k:int(r['p_'+k]) for k in('A','N','Hd','N2','R') if r['p_'+k]==r['p_'+k]}; top,low,e,t=int(r.top_i),int(r.low_i),int(r.i),int(r.break_i); ab=L.a[P['R']]
    bot=min(L.l[v] for k,v in P.items() if k in('A','Hd','R')); pull=L.h[top]-L.l[low]
    if r.pattern=='IHS':
        nk=(L.h[P['N2']]-L.h[P['N']])/(P['N2']-P['N']); line=lambda u:L.h[P['N']]+nk*(u-P['N']); hd=line(P['Hd'])-L.l[P['Hd']]; ls=line(P['A'])-L.l[P['A']]; rs=line(P['R'])-L.l[P['R']]; tilt=abs(L.h[P['N2']]-L.h[P['N']])/hd
        rsN=L.h[P['N2']]-L.l[P['R']]
    else: hd=L.h[P['N']]-bot; ls=rs=rsN=np.nan; tilt=0; line=lambda u:L.h[P['N']]
    pl2=piv(-L.l,2) if False else None
    R_=P['R']; c2=R_+2<=t and all(L.l[R_]<L.l[R_-q] and L.l[R_]<=L.l[R_+q] for q in(1,2)); c2e=R_+2<=e and all(L.l[R_]<L.l[R_-q] and L.l[R_]<=L.l[R_+q] for q in(1,2)); c3=R_+3<=t and all(L.l[R_]<L.l[R_-q] and L.l[R_]<=L.l[R_+q] for q in(1,2,3))
    Hn=max(L.h[P['N']],L.h[P.get('N2',P['N'])])
    return pd.Series(dict(prior=prior(L,P['A'],Hn,bot-1e-9),hd=hd,hd_atr=hd/ab,pull_atr=pull/ab,frac=hd/pull,ls=ls/hd,rs=rs/hd,rsN_atr=rsN/ab,tilt=tilt,bars=R_-P['A'],c2=c2,c3=c3,c2e=c2e,rbars=R_-P.get('N2',P['N']),lowdist=(bot-L.l[low])/pull,r1=r.rr_top,rrn=r.rr_near,rrh=r.rr_height))
d=E[E.method=='reversal']; d=pd.concat([d.drop(columns='bad'),d.apply(rev,axis=1)],axis=1)
def rep(q,nm):
    n=len(q); I=q[q.pattern=='IHS']; o=lambda z:f"{len(z)}/{len(z.drop_duplicates(['side','opp']))}"
    print(f'\n== {nm} rows/opp',o(q),'DB',o(q[q.pattern=='DB']),'IHS',o(I))
    for a,b in {'型の底が押しの底でない':q.bottom_above_low==1,'後の底が左右3本の谷でない':~q.c3,'左右2本でも谷でない(抜けの時)':~q.c2,'左右2本でも谷でない(入る時)':~q.c2e,'下から来た(prior below)':q.prior=='below','上から来た':q.prior=='above','逆:日足':((q.side=='long')&(q.dir_D=='下'))|((q.side=='short')&(q.dir_D=='上')),
      '型の高さ<押しの1/10':q.frac<.1,'<1/5':q.frac<.2,'<1/3':q.frac<1/3,'rr>5':q.rr_top>5,'rr>10':q.rr_top>10,'rr型高<2':q.rr_height<2,'rr近<2':q.rr_near<2,'どちらも<2':(q.rr_height<2)&(q.rr_near<2),'rr>5 かつ 型<1/5':(q.rr_top>5)&(q.frac<.2),'幅<=12本':q.bars<=12,
      '反転2本&底&上から':q.c2&(q.bottom_above_low==0)&(q.prior=='above'),'底&上から':(q.bottom_above_low==0)&(q.prior=='above'),'2本&上から':q.c2&(q.prior=='above'),'2本&底':q.c2&(q.bottom_above_low==0)}.items(): print(f'{a:28s}',o(q[b.astype(bool)]))
    print('IHS: 首の傾き>頭の1/2',o(I[I.tilt>.5]),'>1',o(I[I.tilt>1]),'右肩の深さ<頭の1/5',o(I[I.rs<.2]),'左肩<1/5',o(I[I.ls<.2]),'右肩の深さ(首2から)<1ATR',o(I[I.rsN_atr<1]),'右肩が首2から1〜2本',o(I[I.rbars<=2]))
    print(q[['frac','hd_atr','pull_atr','bars','rr_top','lowdist','fib_big']].describe().loc[['25%','50%','75%','max']].round(3).to_string())
rep(d[d.ladder=='H4>M15'],'H4>M15'); rep(d[d.ladder.isin(['H1>M5','M15>M5'])].drop_duplicates(['side','time','entry','stop']),'small')
d.to_pickle('tmp_rev.pkl'); c.to_pickle('tmp_cont.pkl')
b=pd.read_pickle('tmp_base.pkl'); o3=pd.read_pickle('tmp_atlow3.pkl')
b=b[(b.rr>=2)&~b.over]; o3=o3[(o3.rr>=2)&~o3.over]; k=lambda z:list(zip(z.side,z.time,z.etype)); ok=set(k(o3)); ol=set(zip(o3.side,o3.low)); add=b[[x not in ok for x in k(b)]]
print('\nrise',len(o3),len(b),len(add),'in old opp',sum(x in ol for x in zip(add.side,add.low)),'in old pullback',sum(x in set(zip(o3.side,o3.top)) for x in zip(add.side,add.top)))
# 方法3
print()
import glob
for f in ['tmp_raw_H4.pkl']+sorted(glob.glob('tmp_L_*.pkl')):
    q=pd.read_pickle(f); q=q[q.method=='line_htf']; g=(q.news==0)&(q.fall==0)&(q.band==0)&(q.pull_over==0); z=q[g&(q.rr_top>=2)]; print(f'{f:24s} raw {len(q)} gates-noRR {g.sum()} rr2 {len(z)} opp {len(z.drop_duplicates(["side","opp"]))} touch1/2 {(z.etype=="touch1").sum()}/{(z.etype=="touch2").sum()}  lines {z.line_break.nunique()}')
