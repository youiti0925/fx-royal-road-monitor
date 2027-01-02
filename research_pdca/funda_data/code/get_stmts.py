import sys,os,csv,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import fetch,h
for r in csv.DictReader(open(os.path.join(fetch.C,'..','..','events','events.csv'))):
    if r['type']=='FOMC' and r['date_local']>='2022':
        c=fetch.get('fomc_'+r['date_local']+'.html',r['source'])
        if c!=200: print(c,r['source'])
for y in (2022,2023,2024,2025,2026):
    for l,t in h.links(h.raw(os.path.join(fetch.C,f'boj_state{y}.html'))):
        m=re.match(r'/en/mopo/mpmdeci/(?:state_%d|mpr_%d)/(k\d{6}a)\.(htm|pdf)$'%(y,y),l.strip())
        if m:
            c=fetch.get(f'boj_stmt_{m[1]}.{m[2]}','https://www.boj.or.jp'+l)
            if c!=200: print(c,l)
