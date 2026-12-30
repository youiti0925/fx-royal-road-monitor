"""Build data/*.csv from cached pages (no network). python3 -I -B build.py
Needs: cache filled by fetch.py, pdftotext."""
import csv,os,re,sys,subprocess,datetime as dt
from zoneinfo import ZoneInfo
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import fed,lists,fsa
ROOT=os.path.dirname(H); OUT=os.path.join(ROOT,'data'); A,B=lists.A,lists.B; C=lists.C
UTC,JST=ZoneInfo('UTC'),ZoneInfo('Asia/Tokyo')
W,U='ページに書いてある','不明'
def row(org,speaker,kind,title,date,time,tz,url):
    r=dict(org=org,speaker=speaker,kind=kind,title=title,date_local=date,time_local=time,tz=tz,datetime_utc='',datetime_jst='',time_basis=U,known_from_utc='',url=url,time_end_local='',datetime_end_utc='')
    if time:
        t=dt.datetime.fromisoformat(f'{date}T{time}').replace(tzinfo=ZoneInfo(tz))
        r.update(datetime_utc=t.astimezone(UTC).strftime('%Y-%m-%d %H:%M'),datetime_jst=t.astimezone(JST).strftime('%Y-%m-%d %H:%M'),time_basis=W)
        r['known_from_utc']=r['datetime_utc']
    return r
old=[r for r in csv.DictReader(open(os.path.join(ROOT,'..','funda_data','data','speeches.csv'),encoding='utf-8')) if A<=r['date_local']<=B]
used=set(); out=[]; match={}   # old row index -> new row
def norm(s): return set(re.findall(r'[a-z]+',s.lower()))
def take(pred,title=''):
    c=[i for i,o in enumerate(old) if i not in used and pred(o)]
    if not c: return None
    i=max(c,key=lambda i:len(norm(old[i]['title'])&norm(title))); used.add(i); return i
# FED
for p in fed.rows():
    text=p.get('text') or []
    if p['sec'] not in ('Speeches','Testimony','FOMC Meetings'): continue
    date='%04d-%02d-%02d'%(p['y'],p['m'],int(p['days'].split()[0]) if p['days'] else 0) if p['days'] else ''
    sec=p['sec']
    presser=sec=='FOMC Meetings' and 'Press Conference' in ' '.join(text)
    if not (sec in ('Speeches','Testimony') or presser) or not (A<=date<=B): continue
    m=re.match(r'(\d+):(\d+) ([ap])\.m\.',p['time'])
    time='%02d:%s'%(int(m[1])%12+(12 if m[3]=='p' else 0),m[2]) if m else ''
    if presser:   # page gives 2:00 p.m. for the meeting entry, not for the press conference itself
        r=row('FED','Chair Jerome H. Powell','press_conference','FOMC press conference ('+text[1].split(' Press')[0]+'); page shows only the meeting entry time 2:00 p.m.',date,'','America/New_York',p['url'])
        out.append(r); continue
    speaker=text[0].split('--',1)[1].strip()
    title=' / '.join(text[1:2]) if len(text)>2 else ' / '.join(text[1:])
    last=speaker.split()[-1]
    i=take(lambda o:o['bank']=='FED' and o['date_local']==date and last in o['speaker'],title)
    url=old[i]['url'] if i is not None else p['url']
    r=row('FED',speaker,'testimony' if sec=='Testimony' else 'speech',old[i]['title'] if i is not None else title,date,time,'America/New_York',url)
    out.append(r)
    if i is not None: match[i]=r
# BOJ
EN={'黒田':'KURODA','雨宮':'AMAMIYA','若田部':'WAKATABE','安達':'ADACHI','中村':'NAKAMURA','野口':'NOGUCHI','中川':'NAKAGAWA','高田':'TAKATA','田村':'TAMURA'}
Z='０１２３４５６７８９'
def boj_time(url):
    f=os.path.join(C,'boj_'+url.split('/')[-1])
    if f.endswith('.pdf'): s=subprocess.run(['pdftotext','-l','1',f,'-'],capture_output=True,text=True).stdout
    else: s=re.sub(r'<[^>]+>','',open(f,encoding='utf-8',errors='replace').read())
    s=s.translate(str.maketrans(Z,'0123456789'))
    m=re.search(r'(午前|午後)\s*(\d+)時(半|(\d+)分)?(?=から)',s)
    if not m: return '','Asia/Tokyo'
    h=int(m[2])%12+(12 if m[1]=='午後' else 0); mi=30 if m[3]=='半' else int(m[4] or 0)
    tz='America/New_York' if 'ワシントン' in s[:600] else 'Asia/Kolkata' if 'ベンガルール' in s[:600] else 'Asia/Tokyo'
    return '%02d:%02d'%(h,mi),tz
joint=[]
for p in lists.boj():
    if '理事' in p['speaker']: continue
    if p['kind']=='kaiken':
        name=re.sub(r'（\d+月\d+日分?）.*','',p['title']); time,tz=boj_time(p['url'])
        r=row('BOJ',name,'press_conference',p['title'],p['date'],time,tz,p['url'])
        i=take(lambda o:o['url']==p['url'])
        if p['date'] in ('2022-10-13','2023-02-23','2023-02-25'): joint.append(r)
    else:
        r=row('BOJ',p['speaker'],'speech',p['title'],p['date'],'','Asia/Tokyo',p['url'])
        en=next(v for k,v in EN.items() if p['speaker'].startswith(k))
        i=take(lambda o:o['bank']=='BOJ' and o['kind']=='speech' and o['date_local']==p['date'] and en in o['speaker'].upper())
    out.append(r)
    if i is not None: match[i]=r
# old rows that no list page above contains
for i,o in enumerate(old):
    if i in used: continue
    r=row(o['bank'],o['speaker'],o['kind'],o['title'],o['date_local'],'','America/New_York' if o['bank']=='FED' else 'Asia/Tokyo',o['url'])
    out.append(r); match[i]=r; r['_oldonly']=1
# MOF: FSA minister conference records (the minister is also financial services minister)
# Time zone is stated by neither FSA page; overseas cases below. joint = BOJ pages (city + 現地時間)
jz={b['date_local']:b['tz'] for b in joint}
NOZONE={'2022-09-29','2022-10-12'}   # overseas (ADB annual meeting / G20); page does not say which clock
pages=list(fsa.pages())
for p in pages:
    nz=p['date'] in NOZONE
    tz='' if nz else jz.get(p['date'],'Asia/Tokyo') if '共同記者会見' in p['title'] or 'Ｇ７' in p['title'] else 'Asia/Tokyo'
    if '神田' in p['title'] and p['date']=='2022-09-22': tz='Asia/Tokyo'
    r=row('MOF',p['speaker'],'minister_conference',p['title'],p['date'],'' if nz else p['start'],tz or 'Asia/Tokyo',p['url'])
    if nz: r.update(time_local=p['start'],tz=U,time_end_local=p['end'],time_basis='ページに書いてある(どの国の時刻かは不明)')
    else:
        r['time_end_local']=p['end']
        r['datetime_end_utc']=row('', '', '', '', p['date'],p['end'],tz,'')['datetime_utc']
    r['_page']=p; out.append(r)
assert all(any(p['date']==b['date_local'] and p['start']==b['time_local'] for p in pages) for b in joint),'joint BOJ record not found at FSA'
out.sort(key=lambda r:(r['date_local'],r['datetime_utc'] or r['date_local'],r['org'],r['speaker']))
for n,r in enumerate(out,1): r['event_id']=f'R{n:04d}'
keys=[(r['org'],r['speaker'],r['date_local'],r['time_local'],r['title']) for r in out]
assert len(set(keys))==len(keys),'duplicate'
os.makedirs(OUT,exist_ok=True)
F='event_id,org,speaker,kind,title,date_local,time_local,tz,datetime_utc,datetime_jst,time_basis,known_from_utc,url,time_end_local,datetime_end_utc'.split(',')
with open(os.path.join(OUT,'remarks.csv'),'w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,F,extrasaction='ignore',lineterminator='\n'); w.writeheader(); w.writerows(out)
with open(os.path.join(OUT,'fx_words.csv'),'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('event_id,datetime_jst,speaker,quote_ja,topic,url,answer_or_opening,cut,question_without_answer'.split(','))
    for r in out:
        if '_page' not in r: continue
        q,asked=fsa.quotes(r['_page'])
        for who,s_,role,c in q:
            name='神田財務官' if who=='財務官' else '鈴木大臣'
            w.writerow([r['event_id'],r['datetime_jst'],name,s_,fsa.topic(s_),r['url'],role,c,''])
        if not q:
            w.writerow([r['event_id'],r['datetime_jst'],'鈴木大臣','','質問あり・為替の答の文なし' if asked else '為替の話なし',r['url'],'','','質問はあったが中身を答えず(問に為替あり、答に為替の語の文なし)' if asked else ''])
timed=sum(bool(match[i]['time_local']) for i in match)
print('old in period',len(old),'matched-with-time',timed,'without',len(old)-timed,'missing from new',len(old)-len(match))
print('old-only (not in calendar/list):',[(o['date_local'],o['bank'],o['title'][:40]) for i,o in enumerate(old) if match[i].get('_oldonly')])
import collections
print(len(out),dict(collections.Counter((r['org'],r['kind'],r['time_basis']) for r in out)))
