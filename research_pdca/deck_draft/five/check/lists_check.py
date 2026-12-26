"""一覧の型の高さ・ダウ(作った人の表と pkl)。成績は計算しない。 python lists_check.py <head pkl のフォルダ>"""
import sys, pickle
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd
import own
F = Path(sys.argv[1]); s = pickle.loads((F/"head_small.pkl").read_bytes()); b = pickle.loads((F/"head_big.pkl").read_bytes())
m = own.load(); bars = {t: own.agg(m, {"M1":1,"M5":5,"M15":15,"M30":30,"H1":60,"H4":240}[t]) for t in ("M1","M5","M15","M30","H1","H4")}
st = {t: own.direction(bars[t]) for t in ("M15","M30","H1","H4","M5")}
W = dict(S1="H1",S6="H1",S4="H1",S2="M30",P15="M15",S3="M15",P05="M5"); out = []
for nm, rows in (("遠い線", s["far"]), ("近い線", s["near"]), ("版1", b["ver1"]), ("版2", b["ver2"])):
    for r in rows.to_dict("records"):
        big = nm[0] == "版"; tf = "M5" if big else r["bar_tf"]; sg = 1 if r["side"] == "long" else -1; d = bars[tf]
        low = (d.l if sg > 0 else -d.h).values; hi = (d.h if sg > 0 else -d.l).values; f = r["kind"] if big else r["form"]; neck = r["neck"] if big else r["level"]
        ent, stp = sg*r["entry"], sg*r["stop"]; bottom = low[int(r["low_i"])]; rec = dict(list=nm, form=f, side=r["side"], bottom=r["bottom"], time=r["time"])
        rr = lambda n, dep: (n+dep-ent)/(ent-stp)
        rec["rr_builder"] = rr(sg*neck, sg*neck-bottom); rec["rr_measured"] = np.nan; rec["shape_has_bottom"] = np.nan
        if f == "HS":
            n1, n2, p2 = (int(r[k]) for k in ("hs_n1","hs_n2","hs_p2")); hd = n1+int(np.argmin(low[n1:n2+1])); rec["shape_has_bottom"] = hd == int(r["low_i"])
            line = hi[n1]+(hi[n2]-hi[n1])*(hd-n1)/(n2-n1); rec["rr_measured"] = rr(sg*neck, line-low[hd]); rec["shoulder_ok"] = low[p2] > low[hd]
        elif f == "SH":
            a, z = int(r["s_i"]), int(r["b_i"]); lo = min(int(r["c1_i"]), a); rec["shape_has_bottom"] = lo <= int(r["low_i"]); z = max(z, int(r["c2_i"]))
            rec["rr_measured"] = rr(sg*neck, hi[lo:z+1].max()-low[lo:z+1].min())
        else: rec["rr_measured"] = rec["rr_builder"]
        T = pd.Timestamp(r["time"])
        for lab, h in (("dow_wave", "H4" if big else W[r["ladder"]]), ("dow_h4", "H4"), ("dow_entry", tf)):
            q = np.searchsorted(bars[h].end.values, np.datetime64(T), side="right")-1; rec[lab] = (st[h][q] if h in st else 0) == sg
        out.append(rec)
o = pd.DataFrame(out); o.to_csv(own.HERE/"own_lists.csv", index=False, encoding="utf-8-sig")
o["b2"], o["m2"] = o.rr_builder >= 2, o.rr_measured >= 2
print(o.groupby("list")[["b2","m2","dow_wave","dow_h4"]].sum()); print(o.groupby(["list","form"]).agg(n=("b2","size"), b2=("b2","sum"), m2=("m2","sum"), inshape=("shape_has_bottom","mean")))
print("dup rows", o.duplicated(["list","side","time"]).sum())
