"""FSA minister press conferences. python3 -I -B fsa_fetch.py  (cache: $SPEECH_CACHE/fsa)
Every day of the period: -1.html; while a page exists, try the next number. 1.1 s apart; 403/429 stops.
A 404 means only "not at this URL", not "no conference"."""
import os,sys,datetime as dt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import fetch
fetch.C=os.path.join(fetch.C,'fsa')
d=dt.date(2022,9,1)
while d<=dt.date(2023,2,28):
    for n in (1,2,3):
        name=f'{d:%Y%m%d}.html' if n==1 else f'{d:%Y%m%d}-{n}.html'
        p=os.path.join(fetch.C,name)
        if os.path.exists(p):
            if os.path.getsize(p): continue
            break
        u=f"https://www.fsa.go.jp/common/conference/minister/{d.year}{'b' if d.month>6 else 'a'}/{d:%Y%m%d}-{n}.html"
        code=fetch.get(name,u)
        if code!=200:
            if code==404: open(p,'w').close()
            else: print('ERR',code,u,flush=True)
            break
    d+=dt.timedelta(1)
print('DONE')
