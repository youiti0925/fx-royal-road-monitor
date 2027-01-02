"""別ルートの実験(所有者 M651)。王道の検証ではない。門は通っていない。
絵で見えた前触れを数える。1 分ごとに、その時点までの値動きだけで前触れの有無を決め、
「この先 15 分以内に理想の動き(10 pips 戻さずに 30 pips 以上)が始まる割合」を、前触れあり・なしで比べる。向きも見る。
前触れ:静か=直前 20 分の幅が、直前 4 時間の 20 分ごとの幅の真ん中の半分以下。流れ=直前 2 時間の正味の動きが 4 時間の幅の 4 割以上(その向きを「流れの向き」とする)。
端=今の値段が直前 4 時間の高値・安値から 5 pips 以内。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")].reset_index(drop=True)
g = pd.read_csv(R + "research_pdca/v8_timing116/tables/ideal.csv"); n = len(m)
h, l, c = m.BidHigh, m.BidLow, m.BidClose
r20 = (h.rolling(20).max() - l.rolling(20).min()); med = r20.rolling(240).median(); hi4 = h.rolling(240).max(); lo4 = l.rolling(240).min()
net = c - c.shift(120); quiet = r20 <= .5 * med; tr = np.sign(net).where(net.abs() >= .4 * (hi4 - lo4), 0)
edge_hi = (hi4 - c) <= .05; edge_lo = (c - lo4) <= .05
up = np.zeros(n, bool); dn = np.zeros(n, bool)
for i0, s in zip(g.i0 - (g.i0.iloc[0] * 0), g.side):   # i0 は同じ並びの番号
    a = max(0, i0 - 15); (up if s == 1 else dn)[a:i0 + 1] = True
ok = med.notna() & (pd.Series(m[tc]).diff(240).dt.total_seconds() <= 260 * 60)
per = pd.cut(m[tc], pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"])
def rep(nm, mask, sdir=None):
    o = []
    for p in ["P1", "P2", "P3", "P4"]:
        k = mask & ok & (per == p)
        if sdir is None: o.append(f"{int(k.sum())}分 上{up[k].mean():.1%} 下{dn[k].mean():.1%}")
        else:
            w = np.where(sdir[k] == 1, up[k], dn[k]).mean(); a = np.where(sdir[k] == 1, dn[k], up[k]).mean(); o.append(f"{int(k.sum())}分 同じ向き{w:.1%} 逆{a:.1%}")
    print(nm, " | ".join(o))
rep("いつでも", ok)
rep("静か", quiet); rep("静かでない", ~quiet)
rep("流れあり", tr != 0, tr.values); rep("流れあり+静か", (tr != 0) & quiet, tr.values); rep("流れあり+静かでない", (tr != 0) & ~quiet, tr.values)
rep("流れなし+静か", (tr == 0) & quiet)
rep("高値の端", edge_hi); rep("安値の端", edge_lo); rep("高値の端+静か", edge_hi & quiet); rep("安値の端+静か", edge_lo & quiet)
print("--- 直前 20 分の幅 ÷ ふだん(4 時間の真ん中)ごと。上か下かどちらかが始まる割合と、直前 20 分の向きと同じ向きの割合")
ratio = r20 / med; d20 = np.sign(c - c.shift(20)).values
for lo, hi in ((0, .5), (.5, 1), (1, 1.5), (1.5, 2.5), (2.5, 4), (4, 99)):
    o = []
    for p in ["P1", "P2", "P3", "P4"]:
        k = (ok & (per == p) & (ratio >= lo) & (ratio < hi)).values; same = np.where(d20[k] == 1, up[k], dn[k]).mean(); opp = np.where(d20[k] == 1, dn[k], up[k]).mean()
        o.append(f"{int(k.sum())}分 同じ{same:.1%} 逆{opp:.1%}")
    print(f"  {lo}〜{hi} 倍:", " | ".join(o))
