import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'research_pdca/v7_reading/tools'))
from pick import *
def piv(tf,T,sg,W=5):
    o,h,l,cl=c.arr[tf][:4]; n=c.n_at(tf,T); s=sg*(h if sg>0 else l); x=sg*cl; out=[]
    a=max(W,n-600)
    for j in range(a,n-W):
        if s[j]>=s[j-W:j+W+1].max(): out.append((s[j], bool((x[j+1:n]>s[j]).any())))
    return out
R=[]
for q in D.to_dict('records'):
    if not q['e1_entry']==q['e1_entry']: continue
    sg=int(q['sg']); T=d.end['M5'][int(q['k0'])]; e=sg*q['e1_entry']; st=q['e1_stop_pips']
    maj=[p for tf in('H4','D') for p,b in piv(tf,T,sg) if p>e and not b]+[(np.floor(e)+1)]
    new=100*(min(maj)-e); h1=[(p,b) for p,b in piv('H1',T,sg) if p>e+1e-9]
    small=[100*(p-e) for p,b in h1 if not b and 100*(p-e)<new-.1]
    old=q['e1_tp1_pips']; used=any(abs(100*(p-e)-old)<.15 and b for tf in('H1',) for p,b in piv(tf,T,sg,2))
    R.append((q['id'],st,old,new,len(small),used,str(q['e1_tp1_name'])))
X=pd.DataFrame(R,columns='id st old new n_small used nm'.split())
h=X.nm.str.contains('1時間足')
print(len(X),'今 >=2倍',(X.old/X.st>=2-1e-9).sum(),'新 >=2倍',(X.new/X.st>=2).sum(),'新 <1倍',(X.new/X.st<1).sum(),'pips 中央',X.old.median(),round(X.new.median(),1))
print('1時間足の山谷を利確にした回',h.sum(),'うち終値で越えられていた',(h&X.used).sum(),'| 新で2倍以上のうち手前に1時間足の山谷あり',((X.new/X.st>=2)&(X.n_small>0)).sum())
print(X[X.id=='B017'])
