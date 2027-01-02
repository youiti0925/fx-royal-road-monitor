"""print counts / consistency of data/*.csv"""
import csv,collections,os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data')+'/'
def rd(n): return list(csv.DictReader(open(D+n+'.csv')))
for n in ('us_releases','jp_releases'):
    r=rd(n); c=collections.Counter((x['type'],x['date_local'][:4]) for x in r)
    for t in sorted({x['type'] for x in r}): print(t,[c[t,str(y)] for y in range(2022,2027)])
    print('dup',[k for k,v in collections.Counter((x['type'],x['date_local']) for x in r).items() if v>1])
r=rd('speeches'); print(len(r),sorted(collections.Counter((x['bank'],x['kind']) for x in r).items()))
print(sorted(collections.Counter((x['bank'],x['kind'],x['date_local'][:4]) for x in r).items()))
for x in r:
    if x['jackson_hole']=='1': print('JH',x['date_local'],x['speaker'])
print(sorted({x['speaker'] for x in r}))
print([(x['date'],x['amount_100m_yen']) for x in rd('interventions')])
print([(x['date'][2:],x['target_high_pct'],x['change_bp']) for x in rd('fed_stance')])
c=rd('currency_strength_daily'); print(len(c),c[0]['date'],c[-1]['date'],c[0])
