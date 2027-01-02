"""Official first-print check of the file's Actual column against ALFRED vintages (vintage = release date). No key."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
e = pd.read_csv(HERE/"data/events.csv")
GROUP = {"CPI": "CPIAUCSL,CPILFESL,CPIAUCNS", "jobs": "PAYEMS,UNRATE", "retail": "RSAFS,RSFSXMV"}
def get(job):
    kind, d = job; ids = GROUP[kind]; n = ids.count(",")+1; c = HERE/f"data/alfred/{kind}_{d}.csv"
    if c.exists(): return
    url = f"https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={ids}&vintage_date={','.join([d]*n)}&cosd={','.join(['2020-06-01']*n)}"
    r = subprocess.run(["curl","-sf","-m","60",url], capture_output=True, text=True)
    if not r.returncode and r.stdout.startswith("observation_date"): c.write_text(r.stdout)
(HERE/"data/alfred").mkdir(exist_ok=True)
with ThreadPoolExecutor(2) as ex: list(ex.map(get, [(k, d) for k in GROUP for d in sorted(e[e.kind==k].date.unique())]))
out = []
for kind, ids in GROUP.items():
    for d in sorted(e[e.kind==kind].date.unique()):
        c = HERE/f"data/alfred/{kind}_{d}.csv"
        if not c.exists(): print("fail", kind, d); continue
        v = pd.read_csv(c, index_col=0, na_values=".")
        v.columns = [c.split("_")[0] for c in v.columns]
        def last(c): return v[c].dropna()
        calc = {}
        if kind=="CPI":
            for s, c, k in (("cpi_mm","CPIAUCSL",1),("core_mm","CPILFESL",1),("cpi_yy","CPIAUCNS",12)):
                x = last(c); calc[s] = round(100*(x.iloc[-1]/x.iloc[-1-k]-1), 1)
        elif kind=="jobs":
            x = last("PAYEMS"); calc["nfp"] = round(x.iloc[-1]-x.iloc[-2]); calc["unemp"] = float(last("UNRATE").iloc[-1])
        else:
            for s, c in (("retail_mm","RSAFS"),("retail_core_mm","RSFSXMV")):
                x = last(c); calc[s] = round(100*(x.iloc[-1]/x.iloc[-2]-1), 1)
        for s, val in calc.items():
            a = e[(e.date==d)&(e.series==s)].actual
            if len(a): out.append(dict(date=d, series=s, file=a.iloc[0], official=val, same=abs(a.iloc[0]-val) < 1e-6))
o = pd.DataFrame(out); o.to_csv(HERE/"tables/actual_check.csv", index=False)
print(o.groupby("series").same.agg(["sum","size"])); print(o[~o.same].to_string(index=False))
