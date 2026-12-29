"""page viewer: h.py FILE [text|links] [regex]"""
import sys,os,re,html,gzip
def raw(p):
    if not os.path.exists(p): p+='.gz'
    b=(gzip.open if p.endswith('.gz') else open)(p,'rb').read()
    if re.search(rb'charset=["\']?(shift_jis|x-sjis)',b[:2000],re.I): return b.decode('cp932','replace')
    return b.decode('utf-8','replace')
def text(s):
    s=re.sub(r'(?is)<(script|style).*?</\1>','',s)
    s=re.sub(r'(?i)</(tr|p|li|div|h\d|table)>|<br\s*/?>','\n',s)
    s=re.sub(r'(?i)</t[dh]>',' | ',s)
    s=html.unescape(re.sub(r'<[^>]+>','',s))
    return re.sub(r'\n\s*\n+','\n',re.sub(r'[ \t\xa0]+',' ',s))
def links(s): return [(h,' '.join(html.unescape(re.sub(r'<[^>]+>',' ',t)).split())) for h,t in re.findall(r'(?is)<a\s[^>]*?href="([^"]*)"[^>]*>(.*?)</a>',s)]
if __name__=='__main__':
    s=raw(sys.argv[1]); mode=sys.argv[2]; pat=sys.argv[3] if len(sys.argv)>3 else '.'
    L=text(s).split('\n') if mode=='text' else [f'{h} :: {t}' for h,t in links(s)]
    for l in L:
        if re.search(pat,l,re.I): print(l[:220])
