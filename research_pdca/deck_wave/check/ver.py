"""全部の行を自分の足で確かめる(判断の足まで)。"""
from my import *
E=pd.read_csv('../tables/entries_usdjpy.csv',encoding='utf-8-sig'); m=load(); F={k:frame(m,k) for k in('H4','H1','M15','M5')}; ST={k:dow(F[k]) for k in('H4','H1','M15')}
cal=calendar(); E['T']=pd.to_datetime(E.time)
def chk(r):
    ht,lt=r.ladder.split('>'); s=1 if r.side=='long' else -1; H,L=flip(F[ht],s),flip(F[lt],s); e,t,top,low=int(r.i),int(r.break_i),int(r.top_i),int(r.low_i); b=[]
    T=L.end[e]; en,stp,tg=s*r.entry,s*r.stop,s*r.target
    if pd.Timestamp(T)!=r['T']: b.append('time')
    if abs(L.c[e]-en)>2e-5: b.append('entry')
    j=np.searchsorted(H.end,T,side='right')-1
    if ST[ht][j]!=s: b.append('side')
    rr=(L.h[top]-L.c[e])/(L.c[e]-stp)
    if abs(tg-L.h[top])>2e-5: b.append('target')
    if abs(rr-r.rr_top)>.01 or rr<1.999: b.append('rr')
    if L.h[top+1:e+1].max()>L.h[top]: b.append('over')
    if L.l[top+1:low+1].size and abs(L.l[top+1:e+1].min()-L.l[low])>1e-9: b.append('low_moved')
    if (np.abs((cal-T)/np.timedelta64(1,'m'))<=60).any(): b.append('news')
    if spike(F[lt],e,4,s) or spike(F[ht],j,6,s): b.append('fall')
    if s>0 and 158<=en<=162: b.append('band')
    if r.method!='line_htf' and r.method!='line_ltf':
        P={k[2:]:int(r[k]) for k in r.index if k.startswith('p_') and r[k]==r[k]}
        if r.pattern=='DB': f=lambda u:L.h[P['N']]
        else:
            x,y=(P['N'],P['N2']) if r.pattern=='IHS' else (P['A'],P['N'])
            f=lambda u:L.h[x]+(L.h[y]-L.h[x])/(y-x)*(u-x)
        if not L.c[t]>f(t)+.3*L.a[t]: b.append('nobreak')
        if not L.c[t-1]<=f(t-1)+.3*L.a[t-1]: b.append('already')
        if not(L.c[t+1]>L.c[t] and L.c[t+1]>L.o[t+1]): b.append('nonext')
        R_=P['R']; stop_ref={'DB':min(L.l[P['A']],L.l[R_])if r.pattern=='DB' else 0,'IHS':L.l[R_]}.get(r.pattern)
        if stop_ref is not None and abs(stop_ref-.5*L.a[e]-stp)>2e-5: b.append('stop')
        if L.l[R_+1:e+1].min()<=stp: b.append('stop_hit')
        if L.l[R_+1:e+1].min()<L.l[R_]: b.append('R_undercut')
        if max(P.values())>=t: b.append('point_after_break')
        k=[P[q] for q in ('A','N','Hd','N2','R') if q in P]
        if r.pattern in('DB','IHS') and k!=sorted(k): b.append('order')
        if r.pattern=='IHS' and not(L.l[P['Hd']]<min(L.l[P['A']],L.l[R_])): b.append('head')
        if r.pattern=='DB' and abs(L.l[P['A']]-L.l[R_])>.5*L.a[R_]: b.append('dbtol')
        if L.h[top]<f(top): b.append('neck_above_top')
        if r.etype=='return' and not(L.l[e]<=f(e)+.3*L.a[e] and L.c[e]>f(e)): b.append('noreturn')
        # 型の後、首の手前に終値が戻った抜けか
        if r.etype=='break' and L.c[e]<=f(e): b.append('entry_below_neck')
    else:
        if L.l[top+1:e+1].min()<=stp: b.append('stop_hit')
        if not L.c[e]>s*r.line: b.append('nobounce')
    return ','.join(b)
E['bad']=[chk(r) for _,r in E.iterrows()]
from collections import Counter
for g,d in E.groupby(['ladder','method']): print(g,len(d),Counter(x for v in d.bad for x in v.split(',') if x))
q=E[E.method.isin(['reversal','cont','line_htf'])]
for n,l in (('big4',['H4>M15']),('big1',['H1>M15']),('small',['H1>M5','M15>M5'])):
    d=q[q.ladder.isin(l)].sort_values(['time','ladder','method']).drop_duplicates(['side','time'])
    s=np.where(d.side=='long',1,-1); wk=set((pd.DatetimeIndex(F['M15'].t[F['M15'].t>=np.datetime64('2022-01-07')])+pd.Timedelta('2h')).to_period('W-SAT'))
    # NY17時=日曜開始の週
    d=d.assign(w=(d['T']+pd.Timedelta('2h')).dt.to_period('W-SAT'),day=(d['T']+pd.Timedelta('2h')).dt.date,toptime=[F[l.split('>')[1]].t[i] for l,i in zip(d.ladder,d.top_i)])
    # 向きが続く間の最高値=押しの始まり(山の更新だけで変わる)
    key=[]
    for r in d.itertuples():
        ht=r.ladder.split('>')[0]; g=1 if r.side=='long' else -1; H=flip(F[ht],g); j=np.searchsorted(H.end,np.datetime64(r.T),side='right')-1
        a=j
        while a>0 and ST[ht][a-1]==g: a-=1
        key.append((r.side,ht,H.t[a+int(np.argmax(H.h[a:j+1]))]))
    d['trendtop']=key
    o=d.drop_duplicates(['side','opp']); p=d.drop_duplicates(['side','toptime']); tt=d.drop_duplicates(['trendtop'])
    print('\n==',n,'entries',len(d),'opp',len(o),'pullback(top)',len(p),'trend-extreme',len(tt),'weeks',len(wk))
    for nm,z in(('entries',d),('opp',o),('pullback',p),('trendtop',tt)):
        c=z.w.value_counts(); print(nm,'per week',round(len(z)/len(wk),2),'weeks none',len(wk)-c.size,'days with >=1',z.day.nunique(),'/873 max/wk',c.max())
    if n=='big4':
        g=d.groupby(['side','opp']).size(); print('entries/opp',g.value_counts().sort_index().to_dict())
        g=d.groupby(['side','toptime']).agg(n=('i','size'),o=('opp','nunique')); print('per pullback: opps',g.o.value_counts().sort_index().to_dict(),'max entries',g.n.max())
        print('by year',d.groupby([d['T'].dt.year]).size().to_dict(),p.groupby(p['T'].dt.year).size().to_dict(), 'side',d.side.value_counts().to_dict())
        # 前の入りから4時間以内
E.to_pickle('tmp_E.pkl')
