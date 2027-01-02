"""e-Stat CPI (2020 base) monthly file list per survey month -> cache/estat_cpi_YYYYMM.html.gz"""
import sys,os,gzip,shutil
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import fetch
M=['11010301','11010302','11010303','12040604','12040605','12040606','23070907','23070908','23070909','24101210','24101211','24101212']
months=[(2021,12)]+[(y,m) for y in (2022,2023,2024,2025) for m in range(1,13)]+[(2026,m) for m in range(1,7)]
for y,m in months:
    n=f'estat_cpi_{y}{m:02d}.html'; p=os.path.join(fetch.C,n)
    if os.path.exists(p+'.gz'): continue
    c=fetch.get(n,f'https://www.e-stat.go.jp/stat-search/files?page=1&layout=datalist&toukei=00200573&tstat=000001150147&cycle=1&year={y}0&month={M[m-1]}&tclass1=000001150149')
    if c!=200: print(n,c); continue
    with open(p,'rb') as a, gzip.open(p+'.gz','wb') as b: shutil.copyfileobj(a,b)
    os.remove(p); print(n,c,flush=True)
