import sys,os,re,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import h
def body(f):
    t=h.text(h.raw(f)); return t
for f in sorted(glob.glob('cache/boj_stmt_k2[234]*')):
    f=f[:-3] if f.endswith('.gz') else f
    t=body(f); i=t.find('Statement on Monetary Policy');
    L=t.split('\n'); 
    s=[l.strip() for l in L if re.search(r'(decided|will (conduct|purchase|allow|apply|expand|modify)|reference|around plus and minus|\bunanimous|vote)',l)]
    print('=====',f[-14:]); print(' / '.join(s)[:900])
