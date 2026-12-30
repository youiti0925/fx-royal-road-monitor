"""Parse FSA minister press-conference pages (cache/fsa/YYYYMMDD[-n].html)."""
import re,os,html,glob
import lists
D=os.path.join(lists.C,'fsa')
Z=str.maketrans('０１２３４５６７８９','0123456789')
CORE=r'為替|円安|円高|円相場|ドル高'
PRIO=r'介入|断固|過度|投機|憂慮|緊張感|排除しない|適切な対応'
WEAK=r'過度な|投機|断固|緊張感'
def strip(x): return re.sub(r'\s+','',html.unescape(re.sub(r'<[^>]+>','',x)))
def body(s):
    s=re.sub(r'<!--.*?-->|<script.*?</script>','',s,flags=re.S)
    s=s[s.find('<h1'):]; return s[:s.find('サイトマップ')]
def blocks(s):
    """-> list of (role, who, paragraph); role: opening/answer/question/other"""
    out=[]; sec='opening'; who=''
    for tok in re.split(r'(<h2[^>]*>.*?</h2>|<dt[^>]*>.*?</dt>|<h1[^>]*>.*?</h1>|<p[^>]*a-center[^>]*>.*?</p>)',s,flags=re.S):
        if re.match(r'<h1|<p[^>]*a-center',tok): continue
        if tok.startswith('<h2'): sec='qa' if '質疑' in tok else 'opening'; who=''; continue
        if tok.startswith('<dt'): who=strip(tok).rstrip('）)'); continue
        for para in re.split(r'<br\s*/?>|</p>|</dd>',tok):
            t=strip(para)
            if not t: continue
            m=re.match(r'(大臣|総裁|財務官|問|答)[）)]',t)
            if m: who=m[1]; t=t[m.end():]
            role='question' if who=='問' else 'other' if who=='総裁' else 'opening' if sec=='opening' else 'answer' if who in('大臣','答','財務官') else 'other'
            out.append((role,who,t))
    return out
def pages():
    for p in sorted(glob.glob(os.path.join(D,'20*.html'))):
        s=open(p,encoding='utf-8',errors='replace').read()
        if not s: continue
        n=os.path.basename(p)[:-5]; d=n[:8]; k=n[9:] or '1'
        date=f'{d[:4]}-{d[4:6]}-{d[6:]}'
        if not (lists.A<=date<=lists.B): continue
        b=body(s)
        title=strip(re.search(r'<h1[^>]*>(.*?)</h1>',b,re.S)[1])
        tm=strip(re.search(r'<p[^>]*a-center[^>]*>(.*?)</p>',b,re.S)[1]).translate(Z)
        m=re.search(r'(\d+)時(\d+)分～(\d+)時(\d+)分',tm)
        assert int(re.search(r'(\d+)日',tm)[1])==int(d[6:]),n
        sp=re.match(r'鈴木[^・、]*?大臣(兼内閣府特命担当大臣)?',title)
        yield dict(date=date,title=title,start='%02d:%s'%(int(m[1]),m[2].zfill(2)),end='%02d:%s'%(int(m[3]),m[4].zfill(2)),
            speaker=sp[0] if sp else '鈴木大臣',url=f"https://www.fsa.go.jp/common/conference/minister/{d[:4]}{'b' if int(d[4:6])>6 else 'a'}/{d}-{k}.html",blocks=blocks(b),file=p)
def cut(x,limit=120):
    if len(x)<=limit: return x,'no'
    k=(re.search(PRIO,x) or re.search(CORE,x) or re.match('',x)).start()
    starts=[0]+[i+1 for i,c in enumerate(x) if c=='、']
    a=next((i for i in starts if i<=k<i+limit and (k-i)<limit-10),max(0,k-60))
    y=x[a:a+limit]
    if a+limit<len(x) and '、' in y[k-a+5:]: y=y[:y.rfind('、')+1]
    return y,'yes'
def quotes(pg):
    """-> (list of (who, sentence, role, cut), fx_question_seen)"""
    cand=[]; q=''; asked=False
    for role,who,t in pg['blocks']:
        if role=='question':
            q=t if not q else q+t
            if re.search(CORE+'|為替介入',t): asked=True
            continue
        if role=='other': q=''; continue
        core=re.search(CORE+'|為替介入',t)
        qcore=role=='answer' and re.search(CORE+'|為替介入',q)
        for s in re.findall(r'[^。]+。?',t):
            if re.search(CORE+'|為替介入',s) or (core and re.search(PRIO,s)) or (qcore and re.search(WEAK,s)):
                y,c=cut(s); cand.append((who,y,'冒頭' if role=='opening' else '答',c))
        q=''
    order=sorted(range(len(cand)),key=lambda i:(not re.search(PRIO,cand[i][1]),i))[:6]
    return [cand[i] for i in sorted(order)],asked
def topic(s):
    if '介入' in s: return '介入'
    if re.search('急|投機|変動|一方的',s): return '急な動き'
    if re.search('円安|円高|水準|相場|レート',s): return '為替水準'
    return 'その他'
