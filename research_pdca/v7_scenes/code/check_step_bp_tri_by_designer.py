"""実験。観測専用 / READY通知不可 / 売買未使用。BP の三角 106 行を、線の 2 点と 1 分足から作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False)
t=R('step_bl_tri.csv.gz');a=R('step_bp_main.csv');a=a[a['形']!='e2'];m,_=load();m=m.set_index('t');print(t.tf.value_counts().to_dict())
F={}
for k,f in(('M5','5min'),('M15','15min'),('H1','1h')):
    g=m.resample(f,label='right',closed='left').agg({'BidClose':'last'}).dropna();F[k]=(g.index.values,g.BidClose.values)
T=lambda s:np.datetime64(s,'ns')
rows=[]
for r in t.itertuples():
    x,c=F[r.tf];i=lambda s:np.searchsorted(x,T(s));ua,ub,la,lb=i(r.upper_a_t),i(r.upper_b_t),i(r.lower_a_t),i(r.lower_b_t)
    su=(r.upper_b_px-r.upper_a_px)/(ub-ua);sl=(r.lower_b_px-r.lower_a_px)/(lb-la);f0=i(r.found_t);U=lambda j:r.upper_a_px+su*(j-ua);L=lambda j:r.lower_a_px+sl*(j-la)
    ap=ua+(r.lower_a_px+sl*(ua-la)-r.upper_a_px)/(su-sl) if su!=sl else np.inf
    b=None
    for j in range(f0,min(f0+3000,len(c))):                   # 見つけた足から、終値が初めて外に出た足
        if j>=ap and ap>f0: b=('apex',j,0);break
        if c[j]>U(j):b=('上',j,U(j));break
        if c[j]<L(j):b=('下',j,L(j));break
    rows.append((r.id,ap,b[0] if b else '',x[b[1]] if b else None))
q=t.merge(pd.DataFrame(rows,columns=['id','ap','my','my_t']),on='id')
ok=q.c_status=='抜けた';in_=ok&(q.c_after_apex=='×')&(q.pre_broken=='×')
same=(q.my==q.c_side)&(pd.to_datetime(q.my_t)==pd.to_datetime(q.c_break_t));print('抜けた足(交わる前)',in_.sum(),'一致',(same&in_).sum());print(q[in_&~same][['id','tf','c_side','c_break_t','my','my_t']].head(8).to_string())
s=q.c_side.map({'上':1,'下':-1});risk=(s*(q.c_entry_px-q.c_stop_px)*100).round(1);gain=(s*(q.c_t10_px-q.c_entry_px)*100).round(1)
M=q[in_&(q.c_stop_ok=='置ける')&(risk>0)&(gain/risk>=2-1e-9)].copy();n0=len(M);M=M.sort_values(['c_break_t','id']).drop_duplicates(['c_side','c_break_t','tf','c_entry_px']) 
print('私: 重なり前',n0,'後',len(M),'係',len(a),'両方',len(set(M.id)&set(a.id)),'私だけ',sorted(set(M.id)-set(a.id))[:8],'係だけ',sorted(set(a.id)-set(M.id))[:8])
bo,ao=m.BidOpen,m.AskOpen;bad=0
for r in a.merge(q,on='id').itertuples():
    w=T(r.c_entry_t);z=m.index.values;k=np.searchsorted(z,w);p=(ao if r.c_side=='上' else bo).iloc[k];bad+=abs(p-r.c_entry_px)>.0011
print('入る値段=次の1分足の始値との違い',bad,'/',len(a))
v=q[in_&~same][['id','tf','c_side','found_t','my_t','c_break_t','c_narrowed','c_width_ratio','pre_broken']].copy();v['found_eq_my']=pd.to_datetime(v.found_t)==pd.to_datetime(v.my_t)
g=[];
for r in q[in_&~same].itertuples():
    x,c=F[r.tf];i=lambda s:np.searchsorted(x,T(s));j=i(r.my_t);ua,ub,la,lb=i(r.upper_a_t),i(r.upper_b_t),i(r.lower_a_t),i(r.lower_b_t)
    U=r.upper_a_px+(r.upper_b_px-r.upper_a_px)/(ub-ua)*(j-ua);L=r.lower_a_px+(r.lower_b_px-r.lower_a_px)/(lb-la)*(j-la);g.append(round(100*(c[j]-U if r.my=='上' else L-c[j]),2))
v['はみ出しpips']=g;v['主の106行']=v.id.isin(a.id);print(v.to_string())
print(q[q.id.isin(['BL0129','BL0219','BL0293','BL0415','BL0423'])][['id','tf','c_side','c_break_t','c_entry_px','c_stop_px','c_t10_px']].to_string());z=a.merge(q,on='id');print(z[z.duplicated(['c_side','c_break_t'],keep=False)][['id','tf','c_side','c_break_t','c_entry_px','c_break_key_first']].to_string())
