"""実験。観測専用 / READY通知不可 / 売買未使用。K09_fix_wide(上の足の線か戻りの帯に届いて、正しい側に戻った)を、設計者が 1 分足から別に作り直して照らす。勝ち負けは見ない。"""
import sys,gzip,json;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/'
m=load();m=m[0] if isinstance(m,tuple) else m
m=m.reset_index() if 't' not in m.columns else m
lo=next(c for c in('l','BidLow','low') if c in m);hi=next(c for c in('h','BidHigh','high') if c in m)
t=pd.to_datetime(m.t)
g=pd.DataFrame({'e':(t.dt.floor('5min')+pd.Timedelta('5min')).values,'l':m[lo].values,'h':m[hi].values}).groupby('e').agg(l=('l','min'),h=('h','max'))
E=g.index.values.astype('datetime64[ns]');L=g.l.values;H=g.h.values
y=pd.read_csv(D+'step_by_k09.csv.gz',comment='#',low_memory=False).set_index('id');k31=pd.read_csv(D+'step_bm_items.csv.gz',comment='#',low_memory=False).set_index('id').K31
d=0;bad=[];cnt=0
for p in('halfyear','2y_extra'):
    for s in gzip.open(D+f'step_be_facts_{p}.jsonl.gz','rt'):
        r=json.loads(s);f=r['facts'];i=r['id'];sg=f['sg'];ok=k31[i]=='○' or bool(f['dwave'] and f['dwave']['ans']=='○')
        if not ok and f['extreme'] is not None:
            T=np.datetime64(y.time_utc[i],'ns');b=int(np.searchsorted(E,T,'right'));a=min(int(np.searchsorted(E,np.datetime64(f['extreme_t'],'ns'),'left')),b-1)
            l,h=L[a:b],H[a:b];ext=l.min() if sg>0 else h.max();tol=.25*f['atr4']
            for v in f['h4_lines']+f['d_lines']:
                if sg*(f['close']-v)>=-1e-9 and (((l<=v+1e-9)&(h>=v-1e-9)).any() or abs(ext-v)<=tol+1e-9):ok=True;break
        cnt+=1
        if ok!=(y.K09_fix_wide[i]=='○'):bad.append(i)
print('照らした',cnt,'違い',len(bad),bad[:8])
print('線を通り抜けた時が、戻りの先の足か、その後か(×→○ の行):',int(((y.K09_now=='×')&(y.K09_fix=='○')).sum()),int(((y.K09_now=='×')&(y.K09_fix_wide=='○')&(y.K09_fix!='○')).sum()))
mn=pd.read_csv(D+'step_bp_main.csv',comment='#');k=mn.id[mn.id.isin(y.index)];print('主の行',len(k),{c:int((y.loc[k,c]=='○').sum()) for c in('K09_now','K09_fix','K09_fix_wide','K09_fix24')})
