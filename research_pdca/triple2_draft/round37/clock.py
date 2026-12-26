"""決めた時計(D11)の確かめ。雇用統計と CPI の発表の前後90分で、値段が一番動いた1分が発表の時刻の何分後か。
使い方(big_wave/code で): python ../../triple2_draft/round37/clock.py  成績は見ない。"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0, ".")
import pandas as pd,numpy as np
import record as Rc, rules as Q
j=Q.load(); m=j.book.bars["M1"]; c=pd.read_csv(Rc.CAL,encoding="utf-8-sig",keep_default_na=False)
c=c[(c.event.isin(["NFP","CPI"]))&(c.time_utc!="")]
T=m.t.values; r=(m.h-m.l).values
out={}
for e in c.itertuples():
    t0=pd.Timestamp(f"{e.date_utc} {e.time_utc}")
    best=None
    w={}
    for off in range(-90,91):
        k=np.searchsorted(T,np.datetime64(t0+pd.Timedelta(minutes=off)))
        if k<len(T) and T[k]==np.datetime64(t0+pd.Timedelta(minutes=off)): w[off]=r[k]
    if not w: continue
    b=max(w,key=w.get); out[(e.event,e.time_utc,b)]=out.get((e.event,e.time_utc,b),0)+1
for k,v in sorted(out.items()): print(k,v)
