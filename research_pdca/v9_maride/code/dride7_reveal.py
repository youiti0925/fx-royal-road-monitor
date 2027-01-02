"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride7:dride6 で出た読み方(入る値段が 60 分足の 75 本平均をまだ大きく越えていない所を「入る」)を、まだ見ていない別の 24 枚で先に読んで当たるかを見る。AI 本人が数える。
入る前までしか描いていない絵で先に書いた答え(LOOKED_ALT.csv の dride7_24)。結果は dride5_result.csv(AI 本人が数えた物)。"""
import sys, pandas as pd
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride7_24")
V = R + "research_pdca/v9_maride/tables/"
k = pd.read_csv(V + "dride7_key.csv", comment="#"); lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); lk = lk[lk["count"] == "dride7_24"][["panel", "enter"]].rename(columns={"panel": "micro"})
p = pd.read_csv(V + "dride6_pre.csv", comment="#")[["row", "side", "dist_sma75_60m", "range_1440m", "long_pull"]]; r = pd.read_csv(V + "dride5_result.csv")[["row", "mfe_R", "x0", "x2"]]
q = lk.merge(k, on="micro").merge(p, on="row").merge(r, on="row"); assert len(q) == 24
for v, a in q.groupby("enter"): print(f"入る={v}: {len(a)} 枚 進んだ {(a.mfe_R>=1).sum()} 枚 | 持つ {(a.x0>0).sum()} 勝 {(a.x0<=0).sum()} 敗 {a.x0.sum():+.0f} | X2 {a.x2.sum():+.0f}")
print(f"目と列が合った枚数(入る=yes と 離れ<=1.7): {((q.enter=='yes')==(q.dist_sma75_60m<=1.7)).sum()} / 24")
print(q.sort_values("micro")[["micro", "side", "enter", "dist_sma75_60m", "range_1440m", "mfe_R", "x0", "x2"]].round(1).to_string(index=False))
