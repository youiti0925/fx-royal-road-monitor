import time, sys
from mine import *
sys.path.append(str(ROOT/'research_pdca/deck_wave/code'))
import data as D, scan as S, tables as Tb
m1=M.rename(columns=dict(BidOpen='o',BidHigh='h',BidLow='l',BidClose='c',AskClose='ac'))[['t','o','h','l','c','ac']]
def lists(m, lad):
    h,l=lad.split('>')
    mk=D.Market(m1=m)
    d=S.find(mk,h,l,methods=('reversal','line_htf'))
    d=d[d.method.isin(('reversal','line_htf'))]
    d=Tb.gate(d,**Tb.BASE).copy()
    d['time']=pd.to_datetime(d.time); d['opp']=d.opp.astype(str)
    return d
def mainf(d):
    d=d[(d.time>=START)&(d.time<END)]
    anti=np.where(d.side=='long','下','上')
    return d[(d.dir_D!=anti)&(d.dir_D!='不明')&(d.dir_H4==np.where(d.side=='long','上','下'))]
for lad in ('H1>M5','M15>M5','H4>M15','H1>M15'):
    t0=time.time()
    full=mainf(lists(m1,lad))
    csv=pd.read_csv('../tables/entries_%s_window.csv'%('big' if lad.endswith('M15') and lad[0]=='H' else 'small'),encoding='utf-8-sig',parse_dates=['time'])
    csv=csv[(csv.source==ORIG)&(csv.ladder==lad)]
    k=lambda x:set(zip(x.side,x.time,x.etype,x.entry.round(3),x.stop.round(4),x.target.round(3)))
    a,b=k(full),k(csv)
    print(lad,"rebuilt",len(a),"csv",len(b),"same",len(a&b),"only rebuilt",len(a-b),"only csv",len(b-a),f"{time.time()-t0:.0f}s",flush=True)
