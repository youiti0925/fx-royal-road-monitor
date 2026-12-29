"""10 random rows per file (seed 7); prints the row next to the raw source text so it can be read by eye."""
import sys,os,csv,re,random,glob,gzip,datetime as dt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import h,fetch
R=os.path.join(fetch.C,'..'); C=fetch.C+'/'
def rd(n): return list(csv.DictReader(open(f'{R}/data/{n}.csv')))
def pick(n): r=[x for x in rd(n) if x.get('type') not in ('NFP','CPI')]; return sorted(random.Random(7).sample(r,min(10,len(r))),key=lambda x:x.get('date_local',x.get('date')))
def T(f): return re.sub(r'\s+',' ',h.text(h.raw(C+f)))
def around(t,p,a=80,b=80):
    m=re.search(p,t); return t[max(0,m.start()-a):m.end()+b] if m else 'NOT FOUND'
def longd(d,f='{m} {d}, {y}'):
    x=dt.date.fromisoformat(d); return f.format(m=x.strftime('%B'),d=x.day,y=x.year)
which=sys.argv[1]
for r in pick(which):
    d=r.get('date_local',r.get('date'))
    print('##',d,r.get('time_local',''),r.get('type',''),r.get('reference_period','') or r.get('speaker','') or r.get('label','') or r.get('amount_100m_yen',''))
    u=r.get('source',r.get('url',''))
    if which=='us_releases':
        if r['type'] in ('PCE',) or r['type'].startswith('GDP'): t=T('bea_rel_'+u.split('/news/')[1].replace('/','_')+'.html'); print('  ',around(t,r'(?i)(release at|wire transmission)',20,90),'|',r['name'][:60])
        elif r['type']=='RETAIL': print('  ',around(T(f'census_cal{d[:4]}.html'),'Advance Monthly Sales for Retail and Food Services \\| '+longd(d),0,60))
        elif r['type']=='FOMC': print('  ',around(T(f'fomc_{d}.html'),'For release at',0,30),'|',around(T(f'fomc_{d}.html'),longd(d),0,0))
        else: print('   from events.csv; BLS answers 403, not re-verified')
    elif which=='jp_releases':
        if 'CPI' in r['type']:
            m=re.search(r'survey month (\d{6})',u)
            if m: print('  ',around(T(f'estat_cpi_{m[1]}.html'),('結果の概要（全国）' if r['type']=='JP_CPI' else '結果の概要（東京都区部'),0,110))
            else: print('  ',around(T('estat_cpi.html'),f"{int(r['reference_period'][:4])}年{int(r['reference_period'][5:])}月分 公表日 {d}",10,20))
        elif 'GDP' in r['type']: print('  ',around(T(f"toukei_{u[-9:-5]}.html"),longd(d),0,130))
        elif r['type']=='TANKAN':
            f=u.rsplit('/',1)[1]
            if f.startswith('tk'): print('  ',around(T('boj_tk'+f[2:6]+'.html'),longd(d),60,20))
            else: x=dt.date.fromisoformat(d); print('  ',around(T('tankan_list.html'),f"(?:{x:%b}\\.?|{x:%B}) {x.day}, {x.year} \\|",0,60))
        else:
            k='k'+d[2:4]+d[5:7]+d[8:]+'a'; g=glob.glob(C+f'boj_stmt_{k}.htm*')
            print('  ',around(T(f'boj_stmt_{k}.htm'),longd(d),40,20) if g else '   statement is a PDF (not kept); time/date from events.csv')
    elif which in ('boj_stance','fed_stance'):
        if which=='fed_stance': print('  ',r['target_low_pct'],r['target_high_pct'],'|',around(T(f'fomc_{d}.html'),'Committee decided to',0,190))
        else: t=T('boj_stmt_k'+d[2:4]+d[5:7]+d[8:]+'a.htm'); print('  ',r['decision'],'\n   SRC:',around(t,'held today',0,230),'|',around(t,r'(allow 10-year|will remain at around zero|upper bound of 1.0 percent for these)',60,120))
    elif which=='speeches':
        n='chk_'+re.sub(r'\W','_',u.rsplit('/',1)[1])
        if u.endswith('.pdf'):
            p='/tmp/claude-0/s/297670254253/scratchpad/'+n
            if not os.path.exists(p+'.txt'):
                import subprocess,time; subprocess.run(['curl','-sS','-A','Mozilla/5.0','-o',p,u]); subprocess.run(['pdftotext','-l','1',p,p+'.txt']); os.remove(p); time.sleep(1.1)
            print('  ',re.sub(r'\s+',' ',open(p+'.txt').read())[:150])
        else:
            c=fetch.get(n+'.html',u); t=T(n+'.html'); x=dt.date.fromisoformat(d)
            pat=f"(?:{x:%B}|{x:%b}\\.?) 0?{x.day}, {x.year}|{x.year}年\\s*{x.month}月\\s*{x.day}日|{x.month}月{x.day}日"
            print('  ',c,around(t,pat,30,150))
    elif which=='interventions':
        raw=gzip.open(C+'mof_feio.csv.gz').read().decode('cp932'); x=dt.date.fromisoformat(d)
        print('  ',[l[:90] for l in raw.split('\n') if f',{x:%b},{x.day},' in l and ('令和' in l and str(x.year) in l or l.startswith(','))])
    elif which=='currency_strength_daily':
        p=r['prev_date']
        def val(c,day):
            x=dt.date.fromisoformat(day); m=re.search(rf'(?<!\d)0?{x.day}-{x:%b}-{x:%y}\s*\|\s*([\d.]+)',T(f'h10_{c}.htm'),re.I)
            return m[1] if m else None
        x=dt.date.fromisoformat(d)
        v={c:(T_[0],T_[1]) for c,T_ in {c:(val(c,p),val(c,d)) for c in ('ja','eu','uk','al','ca','sz')}.items()}
        chg={'JPY':float(v['ja'][0])/float(v['ja'][1])-1,'EUR':float(v['eu'][1])/float(v['eu'][0])-1}
        print('  ',v,'| JPY% file',r['JPY_vs_usd_pct'],'recalc',round(chg['JPY']*100,4),'| EUR',r['EUR_vs_usd_pct'],round(chg['EUR']*100,4),'| rank USD/JPY',r['rank_USD'],r['rank_JPY'])
