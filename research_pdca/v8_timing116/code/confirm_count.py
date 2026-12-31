"""別ルートの実験。王道の検証ではない。門は通っていない。
入り方 1(線に触れた後、1 分足で返したのを見てから入る。損切り・利確はチャートの山谷。confirm_pics.py)を、半年分の全部で数える。
先に絵(入った所・損切り・利確・降りた所)を 24 回見て LOOKED_ALT.csv に書いてある事を pic_first が確かめる。
絵 24 回で見えた事(結果が見える絵での感想):勝った回は入って 5 分で +1.5 pips 以上伸びている(11 回のうち 9 勝)。5 分で +1.5 未満の 13 回は 1 勝。
降り方の列:A=損切り・利確だけ。B=入って N 分で +X 未満なら、その足の終値で降りる(勢いが無いと見て諦める。所有者 M671)。N=3・5・10、X=0・1.5・3。
C=B に加えて、+X 以上伸びた回は損切りを入った値段へ上げる。費用 0.5。最長 120 分。同じ足で損切りと利確なら損切り。
2 倍以上(見送りでない)の回と、全部の回を別に出す。前半(〜2022-11)・後半。"""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/fx-royal-road-monitor/research_pdca/v8_timing116/code"); import pic_first; pic_first.require("confirm_all")
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values
e = pd.read_csv(R + "research_pdca/v8_timing116/tables/confirm_entries.csv", dtype={"id": str}); e = e[e.stop_p > 0].reset_index(drop=True)
def run(q, gn=None, gx=None, be=False):
    k, sg = int(q.k), int(q.sg); sl = q.sl
    for x in range(k + 1, k + 121):
        if ((L[x] if sg == 1 else H[x]) - sl) * sg <= 0: return (sl - q.e) * sg * 100
        if ((H[x] if sg == 1 else L[x]) - q.tp) * sg >= 0: return (q.tp - q.e) * sg * 100
        if gn is not None and x - k == gn:
            c = (C[x] - q.e) * sg * 100
            if c < gx: return c
            if be: sl = q.e
    return (C[k + 120] - q.e) * sg * 100
V = [("A 損切り・利確だけ", None, None, False)] + [(f"B {n}分で+{x}未満なら降りる", n, x, False) for n in (3, 5, 10) for x in (0, 1.5, 3)] + [("C 5分で+1.5未満なら降りる+伸びたら損切りを入った値段へ", 5, 1.5, True)]
res = {nm: np.array([run(q, n, x, b) for q in e.itertuples()]) - .5 for nm, n, x, b in V}; F = (e.t < "2022-12-01").values
for lab, k in (("2 倍以上の回", e.ok2x.values), ("全部の回(2 倍に足りない回も)", np.ones(len(e), bool))):
    print(f"== {lab}: {k.sum()} 回(前 {(k&F).sum()}・後 {(k&~F).sum()})")
    for nm in res:
        o = res[nm]; print(f"   {nm}: " + " | ".join(f"{h} 勝{(o[kk]>0).mean():.0%} 1回{o[kk].mean():+.2f} 計{o[kk].sum():+.0f}" for h, kk in (("前", k & F), ("後", k & ~F))))
out = e[["id", "t", "k", "sg", "stop_p", "tgt_p", "ok2x"]].copy()
for nm in res: out[nm.split(" ")[0] + nm.split(" ")[1][:6]] = res[nm].round(1)
out.to_csv(R + "research_pdca/v8_timing116/tables/confirm_count.csv", index=False)
