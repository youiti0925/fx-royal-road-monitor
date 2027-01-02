"""実験。観測専用 / READY通知不可 / 売買未使用。e2(底→山→押し→越える)の行を、1 分足から別に確かめる。形の大きさの列も足す。勝ち負けは無い。"""
import glob, numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'
P=pd.read_csv(D+'step_bj_pre.csv.gz',comment='#',low_memory=False).set_index('id')
E=pd.read_csv(D+'step_bj_e2.csv.gz',comment='#',low_memory=False)
L=[]
for x in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
    m=pd.read_csv(x);m['t']=pd.to_datetime(m.DateTime,format='%m/%d/%Y %H:%M:%S.%f');L.append(m[m.t<'2024-02-01'])
m=pd.concat(L).drop_duplicates('t').sort_values('t').set_index('t');ix=m.index
h,l,c=(m[k].values for k in('BidHigh','BidLow','BidClose'));ask,bid=m.AskOpen.values,m.BidOpen.values
at=lambda t:ix.get_loc(pd.Timestamp(t))
bad={};n=0;O=[]
def err(k,i):bad.setdefault(k,[]).append(i)
for r in E[E.e2_break_t.notna()].itertuples():
    p=P.loc[r.id];s=1 if p.side=='買い' else -1;H,Lo=(h,l) if s>0 else (-l,-h);C=s*c;n+=1
    b,k,u,z=(at(t) for t in(r.e2_bottom_t,r.e2_peak_t,r.e2_push_t,r.e2_break_t))
    if not b<k<u<z:err('順番',r.id);continue
    if not(H[k]>max(H[k-2:k])-1e-9 and H[k]>=max(H[k+1:k+3])-1e-9):err('山',r.id)
    if not(Lo[u]<min(Lo[u-2:u])+1e-9 and Lo[u]<=min(Lo[u+1:u+3])+1e-9):err('押し',r.id)
    if not Lo[u]>Lo[b]:err('押しが底より上',r.id)
    if Lo[b:z+1].min()<Lo[b]-1e-9:err('底が一番安い',r.id)
    if not C[z]>H[k]:err('越えた',r.id)
    if (C[u+2:z]>H[k]+1e-9).any():err('もっと早く越えている',r.id)
    e0=pd.Timestamp(p.e0_t);e2=pd.Timestamp(r.e2_t)
    if r.e2_status=='入る':
        if at(e2)!=z+1:err('次の足で入る',r.id)
        if e2<=e0:err('e0 より後',r.id)
    elif e2!=e0 or ix[z]>=e0:err('e0 と同じ',r.id)
    if abs((ask if s>0 else bid)[at(e2)]-r.e2_px)>.0006:err('値段',r.id)
    rng=np.median(h[z-60:z]-l[z-60:z])
    O.append((r.id,r.e2_status,round(100*(H[k]-Lo[u]),1),round((H[k]-Lo[u])/max(rng,1e-4),2),u-k,round(100*(H[k]-Lo[b]),1),round((H[k]-Lo[u])/max(H[k]-Lo[b],1e-4),2)))
print('確かめた行',n,'合わない',{k:(len(v),v[:5]) for k,v in bad.items()})
S=pd.DataFrame(O,columns='id e2_status e2_dip_pips e2_dip_per_m1range e2_peak_to_push_min e2_rise_pips e2_dip_share'.split())
(open(D+'step_bj3_e2_size.csv','w')).write('# 実験。観測専用 / READY通知不可 / 売買未使用。e2 の形の大きさ。dip=山から押しまで、rise=底から山まで。m1range=直前60本の1分足の高値-安値のまん中。止める条件ではなく、比べるための列。\n'+S.to_csv(index=False))
for a,g in S.groupby('e2_status'):print(a,len(g),'押しの深さpips',g.e2_dip_pips.quantile([.1,.25,.5,.75,.9]).tolist(),'1分足の何本分',g.e2_dip_per_m1range.quantile([.1,.25,.5,.75,.9]).tolist(),'2本分未満',int((g.e2_dip_per_m1range<2).sum()))
