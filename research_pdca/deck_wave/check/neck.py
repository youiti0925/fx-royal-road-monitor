import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from var import *
def f(r):
    L=F[r.ladder.split('>')[1]]; s=1 if r.side=='long' else -1; y=(L.h if s>0 else -L.l); c=s*L.c; t,e=int(r.break_i),int(r.i)
    if r.pattern!='IHS': return pd.Series(dict(t2=True,e2=True,e2m=True,desc=False))
    n1,n2=y[int(r.p_N)],y[int(r.p_N2)]; return pd.Series(dict(t2=c[t]>n2,e2=c[e]>n2,e2m=c[t]>n2+.3*L.a[t],desc=n2<n1))
x=pd.concat([d,d.apply(f,axis=1)],axis=1); o=lambda z:f"{len(z)}/{len(z.drop_duplicates(['side','opp']))}"
for lad in (['H4>M15'],['H1>M5','M15>M5']):
    D=x[x.ladder.isin(lad)].drop_duplicates(['side','time','entry','stop']); C=c[c.ladder.isin(lad)]; l=L[L.ladder.isin(lad)]; I=D[D.pattern=='IHS']; b=lambda s:~s.astype(bool)
    print(lad,'break close not beyond N2',o(I[b(I.t2)]),'entry close not beyond N2',o(I[b(I.e2)]),'break not N2+0.3ATR',o(I[b(I.e2m)]),'of which break-type',o(I[b(I.t2)&(I.etype=='break')]),'rr>10 among',(I[b(I.t2)].rr_top>10).sum(),'of',(D.rr_top>10).sum())
    D=x[x.ladder.isin(lad)]; Cs=C[C.prior1=='below']; k=D.t2.astype(bool); c2=D.c2e.astype(bool); lo=D.bottom_above_low==0
    cnt(pd.concat([D[k],C,l]),'as built + close beyond N2'); cnt(pd.concat([D[k&c2],Cs,l]),'N2 + 2-2 + cont same dir'); cnt(pd.concat([D[k&c2&lo],Cs,l]),'N2 + 2-2 + extreme + cont')
    ny=x[x.ladder.isin(lad)]['T'].dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.hour; print('decided 17:00-18:59 NY',((ny==17)|(ny==18)).sum(),'of',len(D))
