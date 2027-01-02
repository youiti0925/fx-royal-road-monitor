"""Build data/*.csv from cache/ (offline). Run: python3 -I -B code/build.py"""
import os,sys,re,csv,glob,gzip,html,io,datetime as dt,collections
from zoneinfo import ZoneInfo
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import h
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); C=R+'/cache/'; D=R+'/data/'
NY,TK,U=ZoneInfo('America/New_York'),ZoneInfo('Asia/Tokyo'),dt.timezone.utc
MN={m:i+1 for i,m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}
LO=dt.date(2022,1,1); HI=dt.date(2026,12,31)
def pdate(s):
    m=re.search(r'([A-Z][a-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})',s)
    return dt.date(int(m[3]),MN[m[1][:3].lower()],int(m[2])) if m else None
def stamp(d,hm,z):
    if not hm: return '',''
    x=dt.datetime(d.year,d.month,d.day,*map(int,hm.split(':')),tzinfo=z)
    return tuple(x.astimezone(t).strftime('%Y-%m-%d %H:%M') for t in (U,TK))
def clean(s): return ' '.join(html.unescape(re.sub(r'<[^>]+>',' ',s)).split())
def write(n,rows,cols=None):
    with open(D+n,'w',newline='') as f:
        w=csv.DictWriter(f,cols or list(rows[0]));w.writeheader();w.writerows(rows)
    print(n,len(rows),dict(sorted(collections.Counter(next(str(r[k]) for k in ('date_local','date') if k in r)[:4] for r in rows).items())))
def cache_files(p): return sorted(f[:-3] for f in glob.glob(C+p+'.gz'))
def rel(d,hm,z,typ,name,ref,src,conf,note=''):
    u,j=stamp(d,hm,z)
    return dict(date_local=d.isoformat(),time_local=hm,tz_local=str(z),datetime_utc=u,datetime_jst=j,type=typ,name=name,reference_period=ref,confidence=conf,source=src,note=note)
E=list(csv.DictReader(open(R+'/../events/events.csv')))
E=[r for r in E if LO.isoformat()<=r['date_local']<='2026-12-31']
def from_events(types,z):
    o=[]
    for r in E:
        if r['type'] not in types: continue
        hm=dt.datetime.strptime(r['ts_utc'],'%Y-%m-%d %H:%M:%S').replace(tzinfo=U).astimezone(z).strftime('%H:%M') if r['ts_utc'] else ''
        o.append(rel(dt.date.fromisoformat(r['date_local']),hm,z,r['type'],{'NFP':'Employment Situation','CPI':'Consumer Price Index','FOMC':'FOMC statement','BOJ':'BOJ monetary policy decision'}[r['type']],'',r['source'],r['confidence'],('from events.csv; '+r['note']).strip('; ')))
    return o
# ---- US
us=from_events(('NFP','CPI','FOMC'),NY)
urls={}
for f in cache_files('bea_[gp]*_[1-5].html'):
    for l,t in h.links(h.raw(f)):
        if re.match(r'/news/20\d\d/',l): urls[l]=t
for l,t in sorted(urls.items()):
    body=h.text(h.raw(C+'bea_rel_'+l.split('/news/')[1].replace('/','_')+'.html'))
    typ='PCE' if t.startswith('Personal Income and Outlays') else 'GDP'
    m=re.search(r'(?i)(?:release at|wire transmission:?)\s*(\d{1,2}):(\d\d)\s*([ap])\.?m\.?,?\s*(E[SD]?T),?\s*(?:\w+day,?\s*)?([A-Z][A-Za-z]+\.?\s+\d{1,2},?\s+\d{4})',body)
    if m:
        d=pdate(m[5].title()); hm=f'{int(m[1])%12+(12 if m[3].lower()=="p" else 0):02d}:{m[2]}'; conf='official_time'; note=''
    else:
        # archive list date
        d=None
        for f in cache_files('bea_[gp]*_[1-5].html'):
            L=h.text(h.raw(f)).split('\n')
            for i,x in enumerate(L):
                if x.strip(' |')==t:
                    d=pdate(' '.join(L[i+1:i+3])); break
            if d: break
        hm='08:30'; conf='official_date_standard_time'; note='embargo line not found on page; standard BEA time 08:30 ET'
    if not d: print('NO DATE',l); continue
    if typ=='GDP':
        e=re.search(r'(?i)(advance|second|third|initial|updated) estimate',t); typ2='GDP_'+(e[1].lower() if e else 'other')
    else: typ2='PCE'
    if LO<=d<=HI: us.append(rel(d,hm,NY,typ2,t,'',"https://www.bea.gov"+l,conf,note))
seen=set()
for y in (2022,2023,2024,2025,2026):
    s=h.raw(C+f'census_cal{y}.html')
    for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>',s):
        c=[clean(x) for x in re.findall(r'(?is)<td[^>]*>(.*?)</td>',tr)]
        if len(c)>=4 and c[0].startswith('Advance Monthly Sales for Retail'):
            d=pdate(c[1])
            if not d: print('census unparsed',c); continue
            m=re.match(r'(\d+):(\d\d) ([AP])',c[2]); hm=f'{int(m[1])%12+(12 if m[3]=="P" else 0):02d}:{m[2]}'
            if (d,c[3]) in seen or not LO<=d<=HI: continue
            seen.add((d,c[3]))
            us.append(rel(d,hm,NY,'RETAIL',c[0],c[3],f'https://www.census.gov/economic-indicators/calendar-listview-{y}.html','official_time'))
us.sort(key=lambda r:(r['date_local'],r['time_local'],r['type']))
write('us_releases.csv',us)
# ---- JP
jp=from_events(('BOJ',),TK)
for r in jp:
    if r['confidence']=='meeting_end': r['note']='time = meeting end per BOJ minutes (statement at/shortly after); BOJ publishes no fixed announcement time'
# CPI
months=[]
for f in cache_files('estat_cpi_20[0-9]*.html'):
    ym=f[-11:-5]; L=h.text(h.raw(f)).split('\n'); got={}
    for i,l in enumerate(L):
        for key,typ in (('結果の概要（全国）','JP_CPI'),('結果の概要（東京都区部 中旬速報値）','TOKYO_CPI')):
            if key in l and typ not in got:
                for x in L[i:i+8]:
                    m=re.search(r'公開（更新）日 (\d{4}-\d\d-\d\d)',x)
                    if m: got[typ]=dt.date.fromisoformat(m[1]); break
    y,mo=int(ym[:4]),int(ym[4:])
    for typ,d in got.items():
        ry,rm=(y,mo) if typ=='JP_CPI' else (y+mo//12,mo%12+1)
        if LO<=d<=HI:
            jp.append(rel(d,'08:30',TK,typ,'CPI Japan (national)' if typ=='JP_CPI' else 'CPI Tokyo ku-area (preliminary)',f'{ry}-{rm:02d}',
                f'https://www.e-stat.go.jp/stat-search/files?page=1&layout=datalist&toukei=00200573&tstat=000001150147&cycle=1&tclass1=000001150149 (survey month {ym})',
                'official_date_standard_time','date = e-Stat publish date; 08:30 per e-Stat release calendar'+('' if typ=='JP_CPI' else '; reference month inferred (month after the e-Stat page month)')))
s=h.text(h.raw(C+'estat_cpi.html'))
cal=h.raw(C+'estat_cpi.html')
for blk in re.split(r'detail_list_table-tr',cal):
    m=re.search(r'detail_list_header">\s*([^<]+?)\s*</div>.*?detail_list_title">\s*(\d{4})年(\d+)月分[^<]*</div>.*?公表日</li>.*?(\d{4}-\d\d-\d\d)',blk,re.S)
    if not m: continue
    area,y,mo,d=m[1],int(m[2]),int(m[3]),dt.date.fromisoformat(m[4])
    typ='JP_CPI' if area.startswith('全国') else 'TOKYO_CPI'
    if (y,mo)<((2026,7) if typ=='JP_CPI' else (2026,8)) or not LO<=d<=HI: continue
    jp.append(rel(d,'08:30',TK,typ,'CPI Japan (national)' if typ=='JP_CPI' else 'CPI Tokyo ku-area (preliminary)',f'{y}-{mo:02d}','https://www.e-stat.go.jp/release-calendar/statistics/00200573','official_time'))
# GDP
for y in range(2021,2027):
    f=C+f'toukei_{y}.html'; L=h.text(h.raw(f)).split('\n')
    for i,l in enumerate(L):
        m=re.match(r'\s*Quarterly Estimates of GDP for ?(.+?) ?\(The (First|Second) [Pp]reliminary',l)
        if not m: continue
        d=None
        for x in reversed(L[max(0,i-4):i]):
            d=pdate(x)
            if d: break
        if d and LO<=d<=HI:
            jp.append(rel(d,'08:50',TK,'JP_GDP_'+('1st' if m[2]=='First' else '2nd'),'Quarterly Estimates of GDP',m[1],f'https://www.esri.cao.go.jp/en/sna/data/sokuhou/files/{y}/toukei_{y}.html','official_date_standard_time','08:50 per https://www.esri.cao.go.jp/jp/sna/kouhyou/kouhyou_top.html'))
L=h.text(h.raw(C+'tankan_list.html')).split('\n')
for i,l in enumerate(L):
    m=re.match(r'\s*((?:March|June|September|December) (\d{4})) Survey',l)
    if not m: continue
    d=None
    for x in reversed(L[max(0,i-3):i]):
        d=pdate(x)
        if d: break
    if d and LO<=d<=HI: jp.append(rel(d,'08:50',TK,'TANKAN','Tankan (outline)',m[1],'https://www.boj.or.jp/en/statistics/tk/yoshi/index.htm','official_date_standard_time','08:50 per https://www.boj.or.jp/en/statistics/outline/exp/tk/faqtk.htm'))
for f in cache_files('boj_tk2[23]*.html'):
    k=f[-9:-5]; m=re.findall(r'[A-Z][a-z]{2,8}\.? \d{1,2}, 20\d\d',h.text(h.raw(f))); d=pdate(m[0])
    jp.append(rel(d,'08:50',TK,'TANKAN','Tankan (outline)',{'03':'March','06':'June','09':'September','12':'December'}[k[2:]]+' 20'+k[:2],f'https://www.boj.or.jp/en/statistics/tk/yoshi/tk{k}.htm','official_date_standard_time','08:50 per https://www.boj.or.jp/en/statistics/outline/exp/tk/faqtk.htm'))
jp.sort(key=lambda r:(r['date_local'],r['time_local'],r['type']))
write('jp_releases.csv',jp)
# ---- BOJ stance (labels written by hand after reading each statement)
B={'2022-01-18':('Guideline unchanged: -0.1% short rate, 10y JGB yield around 0%','no_change'),
'2022-03-18':('Guideline unchanged (-0.1%, 10y around 0%)','no_change'),
'2022-04-28':('Guideline unchanged; fixed-rate purchases at 0.25% every business day made explicit','easing_kept'),
'2022-06-17':('Guideline unchanged (-0.1%, 10y around 0%)','no_change'),
'2022-07-21':('Guideline unchanged (-0.1%, 10y around 0%)','no_change'),
'2022-09-22':('Rates and YCC unchanged; COVID-19 special funds-supplying operations to be phased out','no_change'),
'2022-10-28':('Guideline unchanged (-0.1%, 10y around 0%)','no_change'),
'2022-12-20':('YCC 10y fluctuation range widened from about +/-0.25 to +/-0.5 points; JGB purchases increased','tightening_step'),
'2023-01-18':('YCC unchanged (10y range about +/-0.5)','no_change'),
'2023-03-10':('YCC unchanged (10y range about +/-0.5)','no_change'),
'2023-04-28':('YCC unchanged; broad-perspective review of monetary policy announced','no_change'),
'2023-06-16':('YCC unchanged (10y range about +/-0.5)','no_change'),
'2023-07-28':('YCC made more flexible: +/-0.5 become references, fixed-rate purchases offered at 1.0%','tightening_step'),
'2023-09-22':('YCC unchanged (+/-0.5 reference)','no_change'),
'2023-10-31':('YCC flexibility increased: 1.0% upper bound becomes a reference; daily fixed-rate offer dropped','tightening_step'),
'2023-12-19':('YCC unchanged (1.0% reference)','no_change'),
'2024-01-23':('YCC unchanged (1.0% reference)','no_change')}
bs=[]
for d,(line,lab) in B.items():
    k='k'+d[2:4]+d[5:7]+d[8:]+'a'
    assert os.path.exists(C+f'boj_stmt_{k}.htm.gz'),k
    j=next(r for r in jp if r['type']=='BOJ' and r['date_local']==d)
    bs.append(dict(date=d,datetime_utc=j['datetime_utc'],decision=line,label=lab,source=f'https://www.boj.or.jp/en/mopo/mpmdeci/state_{d[:4]}/{k}.htm'))
write('boj_stance.csv',bs)
# ---- Fed stance
def frac(s):
    s=re.sub(r'[\u2010-\u2012]','-',s).strip()
    m=re.fullmatch(r'(?:(\d+)-)?(\d+)/(\d+)',s)
    return (int(m[1] or 0)+int(m[2])/int(m[3])) if m else float(s)
fs=[];prev=(0.0,0.25)
for f in cache_files('fomc_20*.html'):
    d=f[-15:-5]
    if d=='2025-08-22': continue
    t=re.sub(r'\s+',' ',re.sub(r'[\u2010-\u2012]','-',h.text(h.raw(f))))
    m=re.search(r'target range for the federal funds rate (?:at |to |by [\d/]+ percentage points? to )?([\d/\-]+) to ([\d/\-]+) percent',t)
    lo,hi=frac(m[1]),frac(m[2]); bp=round((hi-prev[1])*100); prev=(lo,hi)
    j=next(r for r in us if r['type']=='FOMC' and r['date_local']==d)
    fs.append(dict(date=d,datetime_utc=j['datetime_utc'],target_low_pct=lo,target_high_pct=hi,change_bp=bp,label='hike' if bp>0 else 'cut' if bp<0 else 'hold',source=j['source']))
write('fed_stance.csv',fs)
# ---- speeches
sp=[]
def add(d,hm,z,bank,kind,who,title,url,jh=0):
    if LO<=d<=HI:
        u,j=stamp(d,hm,z)
        sp.append(dict(date_local=d.isoformat(),time_local=hm,datetime_utc=u,bank=bank,kind=kind,speaker=who,title=title,jackson_hole=jh,url=url))
for y in range(2022,2027):
    for k,kind in (('sp','speech'),('tm','testimony')):
        s=h.raw(C+f'fed_{k}{y}.html')
        for b in re.split(r'eventlist__time',s)[1:]:
            m=re.search(r'<time[^>]*>\s*(\d+)/(\d+)/(\d{4})',b); a=re.search(r'href="(/newsevents/[^"]+)"[^>]*>(.*?)</a>',b,re.S); w=re.search(r'news__speaker">(.*?)</p>',b,re.S)
            if not (m and a and w) or 'Director' in clean(w[1]): continue
            add(dt.date(int(m[3]),int(m[1]),int(m[2])),'',NY,'FED',kind,clean(w[1]),clean(a[2]),'https://www.federalreserve.gov'+a[1],int('Jackson Hole' in b[:2500].split('row">')[0]))
for y in range(2022,2027):
    s=h.raw(C+f'boj_koen{y}.html')
    for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>',s):
        c=re.findall(r'(?is)<td[^>]*>(.*?)</td>',tr)
        if len(c)<3: continue
        d=pdate(clean(c[0])); who=clean(c[1]); a=re.search(r'href="([^"]+)"',c[2])
        if d and a and 'Governor' in who: add(d,'',TK,'BOJ','speech',who,clean(c[2]),'https://www.boj.or.jp'+a[1])
    for l,t in h.links(h.raw(C+f'boj_kk{y}.html')):
        m=re.match(r'/about/press/kaiken_(\d{4})/kk(\d\d)(\d\d)(\d\d)\w*\.(?:pdf|htm)',l); n=re.search(r'（(?:(\d{4})年)?(\d+)月(\d+)日',t)
        if not (m and n and ('総裁' in t)): continue
        pub=dt.date(2000+int(m[2]),int(m[3]),int(m[4])); mo,day=int(n[2]),int(n[3])
        d=dt.date(int(n[1]) if n[1] else pub.year-(mo>pub.month),mo,day)
        add(d,'',TK,'BOJ','press_conference',t.split('（')[0],t.split(' [PDF')[0],'https://www.boj.or.jp'+l)
sp=list({(r['url'],r['date_local']):r for r in sp}.values())
sp.sort(key=lambda r:(r['date_local'],r['bank'],r['kind'],r['speaker']))
write('speeches.csv',sp)
# ---- interventions
s=open(C+'mof_feio.csv.gz','rb').read(); s=gzip.decompress(s).decode('cp932')
iv=[];yr=None
for row in csv.reader(io.StringIO(s)):
    if len(row)<9: continue
    if row[3].strip().isdigit(): yr=int(row[3])
    mo=row[4].strip()[:3].lower(); day=row[5].strip()
    if mo in MN and day.isdigit() and yr and row[6].strip():
        d=dt.date(yr,MN[mo],int(day))
        if LO<=d<=HI: iv.append(dict(date=d.isoformat(),amount_100m_yen=int(row[6].replace(',','')),direction=row[8].strip(),source='https://www.mof.go.jp/english/policy/international_policy/reference/feio/foreign_exchange_intervention_operations.csv'))
write('interventions.csv',iv)
# ---- currency strength
def series(f):
    out={}
    for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>',h.raw(f)):
        c=[clean(x) for x in re.findall(r'(?is)<t[hd][^>]*>(.*?)</t[hd]>',tr)]
        if len(c)==2:
            m=re.match(r'(\d{1,2})-([A-Z]{3})-(\d\d)$',c[0],re.I)
            if m and re.match(r'[\d.]+$',c[1]): out[dt.date(2000+int(m[3]),MN[m[2].lower()],int(m[1]))]=float(c[1])
    return out
files={'EUR':('eu',1),'GBP':('uk',1),'AUD':('al',1),'CAD':('ca',0),'CHF':('sz',0),'JPY':('ja',0)}
S={k:series(C+f'h10_{a}.htm') for k,(a,_) in files.items()}
broad=series(C+'h10_broad.htm')
days=sorted(set.intersection(*[set(v) for v in S.values()]))
cur=['USD','JPY','EUR','GBP','AUD','CAD','CHF']; cs=[];prev=None
for d in days:
    if prev and d>=LO:
        r={'USD':0.0}
        for k,(a,usd_per) in files.items():
            x=S[k][d]/S[k][prev]; r[k]=(x if usd_per else 1/x)-1
        st={c:sum((1+r[c])/(1+r[o])-1 for o in cur if o!=c)/6*100 for c in cur}
        order=sorted(cur,key=lambda c:-st[c])
        row=dict(date=d.isoformat(),prev_date=prev.isoformat(),usable_from=(d+dt.timedelta(1)).isoformat(),h10_official_release_not_before=(d+dt.timedelta(7-d.weekday())).isoformat())
        for k in cur[1:]: row[f'{k}_vs_usd_pct']=round(r[k]*100,4)
        for c in cur: row[f'strength_{c}']=round(st[c],4)
        row.update(rank_USD=order.index('USD')+1,rank_JPY=order.index('JPY')+1,strongest=order[0],weakest=order[-1])
        b=sorted(broad); 
        row['broad_dollar_pct']=round((broad[d]/broad[prev]-1)*100,4) if d in broad and prev in broad else ''
        cs.append(row)
    prev=d
write('currency_strength_daily.csv',cs)
# ---- K02/K03 timed event windows (+-60 min = K03 width). 'group': which types CORE K02 names literally.
ev=[]
def w(ts_utc,typ,group,conf,src):
    t=dt.datetime.strptime(ts_utc,'%Y-%m-%d %H:%M').replace(tzinfo=U)
    ev.append(dict(date_local=ts_utc[:10],event_utc=ts_utc,event_jst=t.astimezone(TK).strftime('%Y-%m-%d %H:%M'),type=typ,group=group,block_from_utc=(t-dt.timedelta(minutes=60)).strftime('%Y-%m-%d %H:%M'),block_to_utc=(t+dt.timedelta(minutes=60)).strftime('%Y-%m-%d %H:%M'),confidence=conf,source=src))
for r in us+jp:
    if not r['datetime_utc']: continue
    k=r['type']; named=k in ('FOMC','NFP','CPI','PCE','BOJ') or k.startswith('GDP_')
    w(r['datetime_utc'],k,'named_in_K02' if named else 'other',r['confidence'],r['source'])
for r in E:
    if r['type'] in ('ECB','BOE') and r['ts_utc']: w(r['ts_utc'][:16],r['type'],'named_in_K02',r['confidence'],r['source'])
ev.sort(key=lambda r:(r['event_utc'],r['type']))
write('k02_k03_events.csv',ev)
untimed=[r['type']+' '+r['date_local'] for r in us+jp if not r['datetime_utc']]+[r['type']+' '+r['date_local'] for r in E if r['type'] in ('ECB','BOE') and not r['ts_utc']]
print('untimed (not in k02_k03_events.csv):',untimed)
