"""前の試し(check/slant2/probe.py)から study の long まで、決まりを1つずつ変えて場面の数を見る。次に study から1つずつ外す。"""
from mk_long import *
TMP = sys.argv[1]; W = M.World(TMP); LAD = dict(M15=("H4", "H1"), M5=("H1", "M15")); CACHE = {}
def T(lt, K=6, width=.6, gap=3):
    k = (lt, K, width, gap)
    if k not in CACHE: CACHE[k] = sides(W, lt, K, width, gap)
    return CACHE[k]
SD = {(ht, lt, s): Side(W, ht, lt, s) for lt in LAD for ht in LAD[lt] for s in (1, -1)}
def run(lt, K=6, width=.6, gap=3, et=None, rr=2, **kw):
    t = T(lt, K, width, gap); d = pd.concat([scan(SD[ht, lt, s], *t[s], **kw) for ht in LAD[lt] for s in (1, -1)], ignore_index=True); d = d[d.etype == et] if et and len(d) else d; return count(d, rr)
def show(t, r5=True, **kw):
    a = run("M15", **kw); b = run("M5", **kw); print(f"{t:56s} 大2組 入り {a[0]:4d} 場面 {a[1]:4d} = 週{a[1] / 177:.2f} | 小5分 入り {b[0]:4d} 場面 {b[1]:4d} = 日{b[1] / 873:.3f}", flush=True)
for nm, pq in (("抜けた側だけ", False), ("両側とも", True)):
    print("## 試し →", nm); c = dict(broken="any", partner="any", pq=pq, loose=True, span=0, probe=True, et="break"); show("前の試し", **c)
    c["span"] = 20; show("+端20本以上(M039)", **c)
    c["probe"] = False; show("+触れの数え方を study に", **c)
    c.pop("et"); show("+戻りの入りも数える", **c)
    c["loose"] = False; show("+相手の線も終値が1回も越えていない", **c)
    c["partner"] = "best"; show("+相手の側は一番の線1本だけ", **c)
    c["broken"] = "best"; show("+抜けた側も一番の線1本だけ = study", **c)
for nm, pq in (("抜けた側だけ", False), ("両側とも", True)):
    print("## study から1つだけ外す:", nm); b = dict(pq=pq); show("study のまま", **b)
    for t, k in (("抜けた側: どの線の抜けでも", dict(broken="any")), ("相手の側: 形になる線を探す", dict(partner="any")), ("上の2つとも", dict(broken="any", partner="any")), ("一番の線を M039 の順(傾き→一番端)で", dict(order="slope")), ("一番の線を 一番端→傾き で", dict(order="end")),
                 ("相手の線は ATR×0.3 まで越えてよい", dict(loose=True)), ("縮み 0.7→0.85", dict(shrink=.85)), ("縮み 0.7→少しでも縮めばよい(1.0未満)", dict(shrink=.9999)), ("平らな側の抜けも入れる", dict(flat=True)), ("山の数 6→10", dict(K=10)), ("触れの間 3本→2本", dict(gap=2)), ("触れの幅 ATR×0.6→1.0", dict(width=1.)), ("端20本を外す(M039 を外す)", dict(span=0)), ("触れ 2回→1回(M039 を外す)", dict(touch=1)), ("利益2倍を外す", dict(rr=-9)), ("相手探し+縮み1.0未満", dict(broken="any", partner="any", shrink=.9999))): show(t, **{**b, **k})
print("## 所有者の言葉(20本・2回)と資料(K28・上の足・利益2倍・三角の中で入らない)だけ残し、AI の決めを順に全部ゆるめる")
for nm, pq in (("抜けた側だけ", False), ("両側とも", True)):
    c = dict(pq=pq); show(nm + " study", **c)
    for t, k in (("+触れの間 2本", dict(gap=2)), ("+山10", dict(K=10)), ("+相手探し・抜けはどの線でも", dict(broken="any", partner="any")), ("+相手は0.3まで", dict(loose=True)), ("+少しでも縮めばよい", dict(shrink=.9999))): c.update(k); show("  " + t, **c)
