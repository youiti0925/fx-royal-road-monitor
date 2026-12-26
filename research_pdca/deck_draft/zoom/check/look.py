"""先読み試験: 判断の時より後の1分足を、でたらめな値動きに替えて作り直す。6件。ほかに、作り手のコードで決まりを替えた回数。"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'../code')
import numpy as np, pandas as pd, zoom as Z
real=Z.read_m1; full=pd.read_csv('../tables/entries_main.csv'); rng=np.random.default_rng(4242)
base=real()
ix=sorted(list(rng.choice(full.index[full.etype==1],3,replace=False))+list(rng.choice(full.index[full.etype==2],3,replace=False)))
for i in ix:
    r=full.loc[i]; T=pd.Timestamp(r.time); m=base.copy(); k=(m.t>=T).values; n=k.sum()
    c=m.c[~k].iloc[-1]+np.cumsum(rng.normal(0,.05,n)); o=np.r_[m.c[~k].iloc[-1],c[:-1]]
    m.loc[k,'o'],m.loc[k,'c']=o,c; m.loc[k,'h']=np.maximum(o,c)+rng.random(n)*.05; m.loc[k,'l']=np.minimum(o,c)-rng.random(n)*.05
    Z.read_m1=lambda *a,**b:m
    d=Z.find(Z.Market(),Z.MAIN); a=full[full.time<=r.time].reset_index(drop=True); b=d[d.time<=r.time].reset_index(drop=True)
    a.to_csv('/tmp/claude-0/s/297670254253/scratchpad/a.csv',index=False); b[a.columns].to_csv('/tmp/claude-0/s/297670254253/scratchpad/b.csv',index=False)
    b=pd.read_csv('/tmp/claude-0/s/297670254253/scratchpad/b.csv'); a=pd.read_csv('/tmp/claude-0/s/297670254253/scratchpad/a.csv')
    try: pd.testing.assert_frame_equal(a,b,check_dtype=False); ok=True
    except AssertionError as e: ok=str(e)[:200]
    print('lookahead',r.ladder,r.side,r.etype,r.time,len(a),ok,flush=True)
Z.read_m1=real; mk=Z.Market()
def show(name,d):
    p=d.drop_duplicates(['side','time']); o=[]
    for f in (d,d[d.rr_height>=2],d[d.rr_near>=2],d[d.rr_top>=2]): o.append((len(f),len(f.drop_duplicates(['side','time'])),Z.opportunities(f)))
    print(name,'(行,重なりなし,機会) 全部/A/B/直近の端',o,'DB',(d.pattern=='DB').sum(),flush=True)
show('そのまま',Z.find(mk,Z.MAIN))
oi=Z.Scan.inverse_hs; Z.Scan.inverse_hs=lambda self,t,a,b:iter(())
show('二番底だけ',Z.find(mk,Z.MAIN)); show('二番底だけ・抜けた足で入る・幅0(スライド8の絵の読み)',Z.find(mk,Z.MAIN,dict(nextbar=0,margin=0)))
Z.Scan.inverse_hs=oi
show('抜けた足で入る・幅0',Z.find(mk,Z.MAIN,dict(nextbar=0,margin=0)))
