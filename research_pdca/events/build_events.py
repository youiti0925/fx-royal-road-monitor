import json,re,csv,datetime as dt
from zoneinfo import ZoneInfo
Z={'ny':ZoneInfo('America/New_York'),'fr':ZoneInfo('Europe/Berlin'),'ld':ZoneInfo('Europe/London'),'tk':ZoneInfo('Asia/Tokyo')}
rows=[]
BOE1516={u:dt.datetime.strptime(d,'%d %B %Y').date() for u,d in json.load(open('boe1516.json')).items()}
def add(d,hm,z,typ,src,conf,uns=0,note=''):
    ts=''
    if hm:
        h,m=map(int,hm.split(':'))
        ts=dt.datetime(d.year,d.month,d.day,h,m,tzinfo=Z[z]).astimezone(dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    rows.append(dict(ts_utc=ts,type=typ,source=src,confidence=conf,date_local=d.isoformat(),unscheduled=uns,note=note))
def h12(s):
    s=s.replace(' ','').replace('.','').lower()
    if 'noon' in s: return '12:00'
    m=re.match(r'(\d+)(?::(\d\d))?([ap])m',s); h=int(m[1])%12+(12 if m[3]=='p' else 0); return f'{h}:{m[2] or "00"}'
# BLS (release dates = file codes in the archive pages; 08:30 ET)
NFP={2015:'0109 0206 0306 0403 0508 0605 0702 0807 0904 1002 1106 1204',2016:'0108 0205 0304 0401 0506 0603 0708 0805 0902 1007 1104 1202',
2017:'0106 0203 0310 0407 0505 0602 0707 0804 0901 1006 1103 1208',2018:'0105 0202 0309 0406 0504 0601 0706 0803 0907 1005 1102 1207',
2019:'0104 0201 0308 0405 0503 0607 0705 0802 0906 1004 1101 1206',2020:'0110 0207 0306 0403 0508 0605 0702 0807 0904 1002 1106 1204',
2021:'0108 0205 0305 0402 0507 0604 0702 0806 0903 1008 1105 1203',2022:'0107 0204 0304 0401 0506 0603 0708 0805 0902 1007 1104 1202',
2023:'0106 0203 0310 0407 0505 0602 0707 0804 0901 1006 1103 1208',2024:'0105 0202 0308 0405 0503 0607 0705 0802 0906 1004 1101 1206',
2025:'0110 0207 0307 0404 0502 0606 0703 0801 0905 1120 1216',2026:'0109 0211 0306 0403 0508 0605 0702 0807 0904 1002 1106 1204'}
# 2015-01-09 is the Dec-2014 report: not in the archive listing transcribed, so added only if listed
CPI={2015:'0116 0226 0324 0417 0522 0618 0717 0819 0916 1015 1117 1215',2016:'0120 0219 0316 0414 0517 0616 0715 0816 0916 1018 1117 1215',
2017:'0118 0215 0315 0414 0512 0614 0714 0811 0914 1013 1115 1213',2018:'0112 0214 0313 0411 0510 0612 0712 0810 0913 1011 1114 1212',
2019:'0111 0213 0312 0410 0510 0612 0711 0813 0912 1010 1113 1211',2020:'0114 0213 0311 0410 0512 0610 0714 0812 0911 1013 1112 1210',
2021:'0113 0210 0310 0413 0512 0610 0713 0811 0914 1013 1110 1210',2022:'0112 0210 0310 0412 0511 0610 0713 0810 0913 1013 1110 1213',
2023:'0112 0214 0314 0412 0510 0613 0712 0810 0913 1012 1114 1212',2024:'0111 0213 0312 0410 0515 0612 0711 0814 0911 1010 1113 1211',
2025:'0115 0212 0312 0410 0513 0611 0715 0812 0911 1024 1218',2026:'0113 0213 0311 0410 0512 0610 0714 0812 0911 1014 1110 1210'}
NOTE={'2025-10-24':'delayed by 2025 funding lapse','2025-11-20':'delayed by 2025 funding lapse','2025-12-16':'delayed by 2025 funding lapse','2025-12-18':'delayed by 2025 funding lapse','2026-02-11':'later than usual','2026-02-13':'later than usual'}
for typ,D,pg in (('NFP',NFP,'empsit'),('CPI',CPI,'cpi')):
    for y,s in D.items():
        for x in s.split():
            d=dt.date(y,int(x[:2]),int(x[2:]))
            src=f'https://www.bls.gov/bls/news-release/{pg}.htm'
            if d==dt.date(2026,12,10): src='https://www.bls.gov/schedule/news_release/cpi.htm'
            add(d,'8:30','ny',typ,src,'official_date_standard_time',0,NOTE.get(d.isoformat(),''))
for l,h,t,tz,ti in json.load(open('fed.json')):
    if '20200331' in l: continue
    d=dt.datetime.strptime(re.search(r'\d{8}',l)[0],'%Y%m%d').date()
    uns=int('unscheduled' in h or 'notation' in h or '20250822' in l)
    note='longer-run strategy statement, not a rate decision' if ('20200827' in l or '20250822' in l) else ''
    add(d,h12(t) if t else '14:00','ny','FOMC','https://www.federalreserve.gov'+l,'official_time' if t else 'official_date_standard_time',uns,note)
for r in rows:
    if r['type']=='NFP' and r['date_local']=='2015-01-09': r.update(source='https://www.bls.gov/news.release/archives/empsit_01092015.htm',confidence='official_time')
# ECB
CH='; time change source https://www.ecb.europa.eu/press/pr/date/2022/html/ecb.pr220627~73acedf868.en.html'
for d,l in json.load(open('ecb.json')):
    d=dt.datetime.strptime(d,'%d %B %Y').date()
    add(d,'14:15' if d>=dt.date(2022,7,21) else '13:45','fr','ECB','https://www.ecb.europa.eu'+l,'official_date_standard_time',0,'standard release time'+CH)
add(dt.date(2020,3,18),'','fr','ECB','https://www.ecb.europa.eu/press/pr/date/2020/html/ecb.pr200318_1~3949d6f266.en.html','date_only',1,'PEPP announcement; page gives no time')
add(dt.date(2022,6,15),'','fr','ECB','https://www.ecb.europa.eu/press/pr/date/2022/html/ecb.pr220615~2aa3900e0a.en.html','date_only',1,'ad hoc meeting statement; page gives no time')
# BOE
B='https://www.bankofengland.co.uk'; M='january february march april may june july august september october november december'.split()
def boe(d,hm,src,conf,uns=0,note=''): add(d,hm,'ld','BOE',src,conf,uns,note)
def pd(s): return dt.datetime.strptime(s,'%d %B %Y').date()
SPEC={dt.date(2020,8,6):(B+'/news/2020/july/boe-statement-august-monetary-policy-report-and-financial-stability-report','official_time','07:00'),
      dt.date(2020,11,5):(B+'/news/2020/november/time-change-november-monetary-policy-report-and-monetary-policy-committee-decision-and-minutes','official_time','07:00')}
def std(d,u):
    if d==dt.date(2020,5,7): boe(d,'7:00',u,'unverified',0,'date official; 07:00 time has no source found (price range supports it)')
    elif d in SPEC: s,c,t=SPEC[d]; boe(d,t,s,c)
    else: boe(d,'12:00',u,'official_date_standard_time',0,'12 noon per '+B+'/monetary-policy')
for r in json.load(open('boe.json')):
    if r['code']==200 and r['pub']: std(pd(r['pub']),r['u'])
for d in ('2015-01-08','2015-02-05','2015-03-05','2015-04-09','2015-05-11','2015-06-04','2015-07-09'):
    d=dt.date.fromisoformat(d); std(d,f'{B}/news/2015/{M[d.month-1]}/mpc-{M[d.month-1]}-2015')
for y in (2015,2016):
    for i,m in enumerate(M):
        if y==2015 and i<7: continue
        u=f'{B}/monetary-policy-summary-and-minutes/{y}/mpc-{m}-{y}'
        if u in BOE1516: std(BOE1516[u],u)
boe(dt.date(2020,3,11),'7:00',B+'/news/2020/march/boe-measures-to-respond-to-the-economic-shock-from-covid-19','unverified',1,'date official; 07:00 time has no source found (price range supports it)')
boe(dt.date(2020,3,19),'14:30',B+'/monetary-policy-summary-and-minutes/2020/monetary-policy-summary-for-the-special-monetary-policy-committee-meeting-on-19-march-2020','unverified',1,'date official; 14:30 time has no source found; price range only weakly supports it (3.8x, larger moves elsewhere in window)')
# BOJ: statement has no fixed time; use meeting end time from the official minutes
for k,v in sorted(json.load(open('boj.json')).items()):
    d=dt.datetime.strptime(k[1:7],'%y%m%d').date()
    a=re.findall(r'from\s*(\d{1,2}\s?:\s?\d\d\s?[ap]\s?\.\s?m)\s*\.?\s*to\s*(\d{1,2}\s?:\s?\d\d\s?[ap]\s?\.\s?m|(?:12:00 )?noon)',v['text'][:8000])
    nine=[e for s,e in a if s.replace(' ','').startswith('9:00a')]
    end=nine[0] if nine else a[0][1]
    uns=int(k in('g200316.pdf','g200522.pdf'))
    add(d,h12(end),'tk','BOJ',v['url'],'meeting_end',uns,'time = meeting end per minutes; statement released at/shortly after')
add(dt.date(2026,12,18),'','tk','BOJ','https://www.boj.or.jp/en/mopo/mpmdeci/mpr_2026/k261218a.pdf','date_only',0,'minutes not yet published')
rows.sort(key=lambda r:(r['date_local'],r['type']))
import collections
for k,n in collections.Counter((r["type"],r["date_local"]) for r in rows).items():
    if n>1: print("DUP",k,[r["source"] for r in rows if (r["type"],r["date_local"])==k])
import os
os.makedirs('/home/user/fx-royal-road-monitor/research_pdca/events',exist_ok=True)
with open('/home/user/fx-royal-road-monitor/research_pdca/events/events.csv','w',newline='') as f:
    w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
import collections
c=collections.Counter((r['type'],r['date_local'][:4]) for r in rows)
for t in ('FOMC','NFP','CPI','ECB','BOJ','BOE'): print(t,[c[t,str(y)] for y in range(2015,2027)],sum(c[t,str(y)] for y in range(2015,2027)))
print(len(rows),collections.Counter((r['type'],r['confidence']) for r in rows))
