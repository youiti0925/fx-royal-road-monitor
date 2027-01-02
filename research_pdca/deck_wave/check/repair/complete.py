"""前の点検役の作り直し(../my.py)に、今の決まり(頭・右肩2本)を足して、反転の型の一覧と比べる。使い方: python complete.py c2のフォルダ"""
import sys; sys.dont_write_bytecode = True
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent; p = HERE.parent / "my.py"; t = p.read_text()
def sub(a, b, n):
    global t; assert t.count(a) == n, (a, t.count(a)); t = t.replace(a, b)
sub("Rr+rsw<=t)", "Rr+rsw<=t+1)", 2)
sub("if not A<N1<Hd or not PH[N1]", "if A<N1<Hd and L.l[Hd]>L.l[N1:N2+1].min(): continue\n                        if not A<N1<Hd or not PH[N1]", 1)
g = dict(__name__="mine", __file__=str(p)); exec(compile(t, "mine", "exec"), g); m = g["load"]()
for h, l in (("H4", "M15"), ("H1", "M15"), ("M15", "M5"), ("H1", "M5")):
    d, _ = g["reversal"](m, htf=h, ltf=l, rsw=2); b = pd.read_pickle(Path(sys.argv[1]) / f"USDJPY_{h}-{l}_base.pkl"); b = b[b.method == "reversal"]
    K = lambda x: set(zip(x.side, x.time.astype(str), x.etype, x.pattern)); a, c = K(d), K(b); ko = K(b[(b.rr_top >= 2) & (b.pull_over == 0) & (b.news == 0) & (b.fall == 0) & (b.band == 0)])
    print(h, l, "自分", len(a), "一覧", len(c), "同じ", len(a & c), "自分だけ", sorted(a - c)[:4], "一覧だけ", sorted(c - a)[:4], "| 通った物 自分", len(K(d[d.ok])), "一覧", len(ko), "同じ", len(K(d[d.ok]) & ko), flush=True)
