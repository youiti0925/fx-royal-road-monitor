"""別ルートの実験(当初の話:場面の中で、入るタイミングを値動きから見つける。所有者 M630・M655)。王道の検証ではない。門は通っていない。
半年分の場面 11,333 回(すぐ入る、±10 pips、費用 0.5。use_hints.csv の x0)について、入る前の波の特徴(wave_halfyear.csv の入る前の列だけ)を全部まとめて機械に見せ、
前半(〜2022-11)で習わせて後半(2022-12〜)で当てる。逆(後半で習わせて前半で当てる)も出す。点の上位 30%・20%・10%・5% の勝率と pips。
入った後の列(tf*, ta*, c*, mfe*, mae*)は使わない。(1 回目は mfe60 などを消し忘れて勝率 100% と出た。入った後の値を見ていただけ。消して数え直した)"""
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
R = "/home/user/fx-royal-road-monitor/research_pdca/v8_timing116/tables/"
w = pd.read_csv(R + "wave_halfyear.csv", dtype={"id": str}); u = pd.read_csv(R + "use_hints.csv", dtype={"id": str}); d = w.merge(u, on="id")
import re
post = [c for c in d.columns if re.match(r"^(tf|ta|c)\d+$", c) or c.startswith(("mfe", "mae")) or c in ( "x0", "x1", "id", "half", "time", "time_utc", "side", "win", "pips")]
X = d.drop(columns=post).select_dtypes("number"); print(len(d), "回", list(X.columns))
y = (d.x0 > 0).astype(int).values; first = (d.half == "前").values
for nm, a, b in (("前半→後半", first, ~first), ("後半→前半", ~first, first)):
    gb = HistGradientBoostingClassifier(max_iter=150, learning_rate=.04, max_leaf_nodes=8, min_samples_leaf=100, l2_regularization=2.0, random_state=0).fit(X[a], y[a])
    p = gb.predict_proba(X[b])[:, 1]; yy = y[b]; r = d.x0.values[b]; s = f"{nm} 全体 {len(yy)}回 勝{yy.mean():.0%} {r.sum():+.0f}"
    for q in (.30, .20, .10, .05):
        k = p >= np.quantile(p, 1 - q); s += f" | 上位{q:.0%} {int(k.sum())}回 勝{yy[k].mean():.0%} {r[k].sum():+.0f}"
    k = p <= np.quantile(p, .10); s += f" | 下位10% 勝{yy[k].mean():.0%} {r[k].sum():+.0f}"; print(s)
