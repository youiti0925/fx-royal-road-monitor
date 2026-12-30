"""Parse Federal Reserve monthly calendar pages. python3 -I -B fed.py  -> prints JSON lines of all panels."""
import re,os,json,html,sys
C=os.environ.get('SPEECH_CACHE','/tmp/claude-0/s/297670254253/scratchpad/speech_cache')
M=['january','february','march','april','may','june','july','august','september','october','november','december']
MONTHS=[(2022,m) for m in (9,10,11,12)]+[(2023,1),(2023,2)]
def clean(x): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',x))).strip()
def rows():
    for y,m in MONTHS:
        name=f'fed_{y}-{M[m-1]}.html'
        h=open(os.path.join(C,name),encoding='utf-8',errors='replace').read()
        h=re.sub(r'<!--.*?-->','',h,flags=re.S)
        sec=''
        for part in re.split(r'(?=<div class="panel [^"]*unstyled|<div class="panel panel-unstyled|<h4)',h):
            if part.startswith('<h4'):
                sec=clean(part.split('</h4>')[0]); continue
            if not re.match(r'<div class="panel[^"]*unstyled',part): continue
            col=re.split(r'<div class="col-xs-\d[^"]*">',part)
            if len(col)<4: yield dict(month=name,sec=sec,bad=clean(part)[:200]); continue
            ps=lambda s:[clean(p) for p in re.findall(r'<p[^>]*>(.*?)</p>',s,re.S) if clean(p) and 'watchLive' not in p]
            yield dict(month=name,sec=sec,time=' / '.join(ps(col[1])),text=ps(col[2]),days=' '.join(ps(col[3])),y=y,m=m,
                url=f'https://www.federalreserve.gov/newsevents/{y}-{M[m-1]}.htm')
if __name__=='__main__':
    for r in rows(): print(json.dumps(r,ensure_ascii=False))
