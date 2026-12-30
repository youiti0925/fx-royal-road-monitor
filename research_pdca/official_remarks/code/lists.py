"""List pages -> in-period rows (JSON lines). python3 -I -B lists.py {boj|mof}"""
import re,sys,json,os,html
C=os.environ.get('SPEECH_CACHE','/tmp/claude-0/s/297670254253/scratchpad/speech_cache')
A,B='2022-09-01','2023-02-28'
def read(n): return open(os.path.join(C,n),encoding='utf-8',errors='replace').read()
def clean(x): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',x))).strip()
def boj():
    out=[]
    for kind in ('kaiken','koen'):
        for y in (2022,2023):
            for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',read(f'boj_{kind}_{y}.html'),re.S):
                td=re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S); u=re.findall(r'href="([^"]+)"',tr)
                if not td or not u: continue
                c=[clean(x) for x in td]
                d=re.match(r'(\d{4})年\s*(\d+)月\s*(\d+)日',c[0])
                if not d: continue
                date='%04d-%02d-%02d'%tuple(map(int,d.groups()))
                title=c[-1]
                if kind=='kaiken':   # list date is publication date; event date is in title
                    m=re.search(r'（(\d+)月(\d+)日分?）',title)
                    if not m: print('NODATE',title,file=sys.stderr); continue
                    yy=int(date[:4])-(1 if int(m[1])==12 and date[5:7]=='01' else 0)
                    date='%04d-%02d-%02d'%(yy,int(m[1]),int(m[2]))
                if A<=date<=B:
                    out.append(dict(kind=kind,date=date,speaker=c[1] if kind=='koen' else '',title=re.sub(r'\s*\[PDF.*?\]','',title),url='https://www.boj.or.jp'+u[0]))
    return out
if __name__=='__main__':
    for r in boj(): print(json.dumps(r,ensure_ascii=False))
