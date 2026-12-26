from my import *
d=pd.read_pickle('tmp_rev.pkl'); c=pd.read_pickle('tmp_cont.pkl'); E=pd.read_pickle('tmp_E.pkl'); L=E[E.method=='line_htf']
F={k:frame(load(),k) for k in('M15','M5')}
def cnt(q,nm):
    q=q.sort_values(['T','ladder','method']).drop_duplicates(['side','time']); q=q.assign(w=(q['T']+pd.Timedelta('2h')).dt.to_period('W-SAT'),day=(q['T']+pd.Timedelta('2h')).dt.date,tt=[F[l.split('>')[1]].t[i] for l,i in zip(q.ladder,q.top_i)])
    o=q.drop_duplicates(['side','opp']); p=q.drop_duplicates(['side','tt']); print(f'{nm:52s} {len(q)}/{len(o)} opp/wk {len(o)/177:.2f} /day {len(o)/873:.2f} | first per pullback {len(p)} /wk {len(p)/177:.2f} /day {len(p)/873:.2f} none-weeks {177-p.w.nunique()} days {p.day.nunique()}')
near=lambda q:q[q.rr_near>=2]; ag=lambda q:q[~(((q.side=='long')&(q.dir_D=='下'))|((q.side=='short')&(q.dir_D=='上')))]
for lad in (['H4>M15'],['H1>M5','M15>M5']):
    D=d[d.ladder.isin(lad)]; C=c[c.ladder.isin(lad)]; l=L[L.ladder.isin(lad)]; print(lad)
    Cs=C[C.prior1=='below']; Cl=C[C.prior0=='below']; c2=D.c2e.astype(bool); lo=D.bottom_above_low==0
    J=lambda *a:pd.concat(a)
    cnt(J(D,C,l),'as built'); cnt(J(D,Cs,l),'- cont opposite (strict)'); cnt(J(D,Cl,l),'- cont opposite (lenient)')
    cnt(J(D[c2],Cs,l),'+ last bottom confirmed 2-2 by entry'); cnt(J(D[lo],Cs,l),'+ holds pullback extreme'); X=J(D[c2&lo],Cs,l); cnt(X,'+ both'); cnt(near(J(D,C,l)),'as built, nearest line >=2 (M162 Q7)'); cnt(near(X),'both + nearest line'); cnt(ag(J(D,C,l)),'as built, daily not against'); cnt(ag(X),'both, daily not against')
    cnt(J(D[D.prior!='below'],Cs,l),'reversal entered from opposite move')
import csv; r=list(csv.DictReader(open('../FIDELITY.csv',encoding='utf-8-sig'))); print([x['id'] for x in r if x['status']=='implemented'])
print('max price',load().h.max())
