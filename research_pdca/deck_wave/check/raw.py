# 作った人の find() を、しぼる前の一覧と、方法3の幅のために動かす(回数だけ)
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'../code')
from concurrent.futures import ProcessPoolExecutor
import data as D, scan as S
V=dict(raw_H4=(('H4','M15'),{},('reversal','cont','line_htf')),raw_H1=(('H1','M5'),{},('reversal','cont','line_htf')),raw_M15=(('M15','M5'),{},('reversal','cont','line_htf')),raw_H1b=(('H1','M15'),{},('reversal','cont','line_htf')))
L={'touch2':dict(ltouch=2),'lk3':dict(lk=3),'lk2':dict(lk=2),'tol1':dict(ltol=1.),'both':dict(lboth=1),'color':dict(confirm='color'),'look250':dict(look=250),
 'dep.5':dict(depart=.5),'t2lk3':dict(ltouch=2,lk=3),'t2both':dict(ltouch=2,lboth=1),'t2lk2':dict(ltouch=2,lk=2),'lk3both':dict(lk=3,lboth=1),'t2lk3color':dict(ltouch=2,lk=3,confirm='color'),'t2lk3tol1':dict(ltouch=2,lk=3,ltol=1.),'nonext':dict(nextbar=0)}
for k,v in L.items(): V['L_'+k]=(('H4','M15'),v,('line_htf',))
def f(k):
    l,p,m=V[k]; d=S.find(D.Market(),*l,p,m); d.to_pickle(f'tmp_{k}.pkl'); return k,len(d)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(f,V): print(*r,flush=True)
