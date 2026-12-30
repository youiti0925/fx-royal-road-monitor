"""Polite cached fetch: python3 -I -B fetch.py NAME URL [NAME URL ...]
Cache dir: env SPEECH_CACHE (outside the repo). Log in <cache>/_log.tsv. Stops on 403/429."""
import sys,os,subprocess,time
C=os.environ.get('SPEECH_CACHE','/tmp/claude-0/s/297670254253/scratchpad/speech_cache')
def get(name,url):
    os.makedirs(C,exist_ok=True); p=os.path.join(C,name)
    if os.path.exists(p): return 200
    r=subprocess.run(['curl','-sSL','--compressed','-m','40','-A','Mozilla/5.0','-o',p,'-w','%{http_code}',url],capture_output=True,text=True)
    code=r.stdout.strip() or '000'
    with open(os.path.join(C,'_log.tsv'),'a') as f: f.write(f'{name}\t{code}\t{url}\t{r.stderr.strip()[:150]}\n')
    if code!='200' and os.path.exists(p): os.remove(p)
    time.sleep(1.1)
    if code in ('403','429'): sys.exit(f'STOP {code} {url}')
    return int(code)
if __name__=='__main__':
    a=sys.argv[1:]
    for n,u in zip(a[::2],a[1::2]): print(n,get(n,u),os.path.getsize(os.path.join(C,n)) if os.path.exists(os.path.join(C,n)) else 0)
