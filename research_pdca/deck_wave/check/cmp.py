from my import *
e=pd.read_csv('../tables/entries_usdjpy.csv',encoding='utf-8-sig'); print(e.groupby(['frame','method']).size())
b=e[(e.ladder=='H4>M15')&(e.method=='reversal')].drop_duplicates(['side','time','etype']).copy(); b['time']=pd.to_datetime(b.time)
d=pd.read_pickle('tmp_base.pkl'); d=d[d.ok]
k=['side','time','etype']; x=b.merge(d,on=k,how='outer',suffixes=('_b','_m'),indicator=True)
print(x._merge.value_counts()); y=x[x._merge=='both']
print('max diff',*(np.abs(y[c+'_b']-y[c+'_m']).max() for c in('entry','stop','target')),'rr',np.abs(y.rr_top-y.rr).max(),'pattern same',(y.pattern_b==y.pattern_m).all())
for c in('A','N','Hd','N2','R'): print(c,(y['p_'+c+'_b'].fillna(-1)!=y['p_'+c+'_m'].fillna(-1)).sum(),end=' ')
print(); print(x[x._merge!='both'][k+['pattern_b','pattern_m','entry_b','entry_m']])
m=load(); L=frame(m,'M15'); mt=m.t.values
def opp(d):
    r=[]
    for s,i in zip(d.side,d.low):
        a,z=np.searchsorted(mt,[L.t[i],L.end[i]]); r.append((s,mt[a+(np.argmin(m.l.values[a:z]) if s=='long' else np.argmax(m.h.values[a:z]))]))
    return r
for n in('base','rsw2','rsw3','atlow0','atlow2','atlow3'):
    q=pd.read_pickle(f'tmp_{n}.pkl'); q=q[q.ok]; print(n,len(q),'opp',len(set(opp(q))),'pullbacks(top)',len(set(zip(q.side,q.top))), q.pattern.value_counts().to_dict())
