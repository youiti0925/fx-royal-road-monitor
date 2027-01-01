"""実験。観測専用 / READY通知不可 / 売買未使用。BK5 の B と C を、線の値段と 5 分足から別に作り直して照らす(水平と首の線)。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
d=pd.read_csv('research_pdca/v7_scenes/tables/step_bk5_points.csv.gz',comment='#',low_memory=False)
m,_=load();m=m.set_index('t');g=m.resample('5min',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();x=g.index.values;H,L,C=g.BidHigh.values,g.BidLow.values,g.BidClose.values
T=lambda c:pd.to_datetime(d[c]).values
ia,ib,ic,iD=[np.searchsorted(x,T(c)) for c in('A_t','B_t','C_t','D_t')];s=np.where(d.side=='買い',1,-1);k=dict(順=0,時刻=0,A値=0,B値=0,C値=0,D値=0,B一番遠い=0,C一番近い=0,A一番手前=0,数=0);ex={}
for i in range(len(d)):
    if d.kind[i] not in('水平','首'):continue
    if T is None or ia[i]<30:continue
    k['数']+=1;v=s[i];far=H if v>0 else L;near=L if v>0 else H;br=iD[i]-int(d.break_ago_bars[i])
    def bad(n,c):
        if c:k[n]+=1;ex.setdefault(n,[]).append(d.id[i])
    bad('順',not ia[i]<=ib[i]<=ic[i]<=iD[i]);bad('D値',abs(C[iD[i]]-d.D_px[i])>1.1e-3);bad('A値',abs(near[ia[i]]-d.A_px[i])>1.1e-3);bad('B値',abs(far[ib[i]]-d.B_px[i])>1.1e-3)
    same=ib[i]==ic[i];bad('C値',abs((C if same else near)[ic[i]]-d.C_px[i])>1.1e-3)
    if not same:bad('B一番遠い',v*(far[max(br,0):ic[i]]*v).max()!=far[ib[i]] and abs((far[br:ic[i]]*v).max()*v-d.B_px[i])>1.1e-3);bad('C一番近い',v*(near[ic[i]:iD[i]+1]*v).min()-d.C_px[i]<-1.1e-3 if v>0 else (near[ic[i]:iD[i]+1]).max()-d.C_px[i]>1.1e-3)
    a=near[ia[i]:br+1]*v;bad('A一番手前',a.min()<d.A_px[i]*v-1.1e-3)
print(k);print({n:e[:5] for n,e in ex.items()})
for q in ex.get('B一番遠い',[])[:6]:
    i=int(np.where(d.id==q)[0][0]);br=iD[i]-int(d.break_ago_bars[i]);v=s[i];f=(H if v>0 else L)[br:ic[i]+1];j=br+int(np.argmax(f*v));print(q,d.side[i],'抜けた足から',ib[i]-br,ic[i]-br,iD[i]-br,'B',d.B_px[i],'作り直し',f[j-br],'その足',j-br)
