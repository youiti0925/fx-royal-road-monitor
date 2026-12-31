"""別ルートの実験(所有者 M645「先入観捨てろ／新しい角度もね」、M654「それを探すのがあなたの仕事やろ」)。王道の検証ではない。門は通っていない。
AI が形を決めて試すのをやめ、値動きの特徴を 60 個ほど並べて、どの組み合わせの後に上(下)へ先に 10 pips 動くかを機械に探させる。
5 分ごとの足の終値で、その時点までの 1 分足だけから特徴を作る。答え = その終値から +10 pips と −10 pips のどちらに先に届くか(同じ足なら負け、240 分で打ち切り)。
確かめ方:前の期間で習わせ、後の期間(習わせていない)で当てる。P1→P2、P1+P2→P3、P1〜P3→P4。点の高い上位 10%・5%・2% の勝率と pips(費用 0.5)を見る。
出力: tables/learn_scores.csv(time, p_up, y_up, y_dn, per)、特徴の効き具合。期間 2022-02-11〜2024-01-31。"""
import glob, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")].reset_index(drop=True)
T = m[tc]; O, H, L, C = m.BidOpen, m.BidHigh, m.BidLow, m.BidClose; n = len(C); Tm = T.values.astype("datetime64[m]").astype(np.int64)
F = pd.DataFrame(index=m.index)
for w in (1, 2, 3, 5, 10, 20, 30, 60, 120, 240, 480, 1440): F[f"ret{w}"] = (C - C.shift(w)) * 100
for w in (5, 10, 20, 60, 240, 1440):
    hi, lo = H.rolling(w).max(), L.rolling(w).min(); F[f"rng{w}"] = (hi - lo) * 100; F[f"pos{w}"] = (C - lo) / (hi - lo + 1e-9)
    F[f"dhi{w}"] = (hi - C) * 100; F[f"dlo{w}"] = (C - lo) * 100
for w in (20, 60, 240): ma = C.rolling(w).mean(); F[f"dma{w}"] = (C - ma) * 100; F[f"sma{w}"] = (ma - ma.shift(w // 2)) * 100
med = F.rng20.rolling(240).median(); F["act20"] = F.rng20 / med; F["act5"] = F.rng5 / (F.rng5.rolling(240).median()); F["sq"] = F.rng20 / F.rng240
F["eff60"] = F.ret60 / F.rng60; F["eff240"] = F.ret240 / F.rng240; F["eff20"] = F.ret20 / F.rng20
F["body"] = (C - O) * 100; F["upw"] = (H - np.maximum(C, O)) * 100; F["dnw"] = (np.minimum(C, O) - L) * 100
F["body5"] = (C - O.shift(4)) * 100; F["upw5"] = (H.rolling(5).max() - np.maximum(C, O.shift(4))) * 100; F["dnw5"] = (np.minimum(C, O.shift(4)) - L.rolling(5).min()) * 100
F["upshare20"] = (C > O).rolling(20).mean(); F["std20"] = C.diff().rolling(20).std() * 100; F["std240"] = C.diff().rolling(240).std() * 100
F["round"] = ((C * 100) % 50).where(lambda s: s < 25, 50 - (C * 100) % 50); F["round100"] = (C * 100) % 100
mod = T.dt.hour * 60 + T.dt.minute; F["tsin"] = np.sin(2 * np.pi * mod / 1440); F["tcos"] = np.cos(2 * np.pi * mod / 1440); F["mod"] = mod; F["dow"] = T.dt.dayofweek; F["min_in_hr"] = T.dt.minute
# 10 pips の波:今の波の向き・大きさ・前の波に対する戻りの割合・山谷からの時間
Hv, Lv, Cv = H.values, L.values, C.values; d = 1; ext = Hv[0]; ei = 0; prev_ext = Lv[0]; prev2 = Hv[0]
leg_dir = np.zeros(n); leg_sz = np.zeros(n); leg_age = np.zeros(n); prev_sz = np.zeros(n); from_ext = np.zeros(n)
for i in range(1, n):
    if d == 1:
        if Hv[i] > ext: ext, ei = Hv[i], i
        elif Lv[i] <= ext - .10: prev2, prev_ext = prev_ext, ext; d = -1; ext, ei = Lv[i], i
    else:
        if Lv[i] < ext: ext, ei = Lv[i], i
        elif Hv[i] >= ext + .10: prev2, prev_ext = prev_ext, ext; d = 1; ext, ei = Hv[i], i
    leg_dir[i] = d; leg_sz[i] = abs(ext - prev_ext) * 100; leg_age[i] = i - ei; prev_sz[i] = abs(prev_ext - prev2) * 100; from_ext[i] = abs(Cv[i] - ext) * 100
F["leg_dir"] = leg_dir; F["leg_sz"] = leg_sz; F["leg_age"] = leg_age; F["prev_sz"] = prev_sz; F["from_ext"] = from_ext; F["leg_ratio"] = leg_sz / (prev_sz + 1e-9)
idx = np.array([i for i in range(1500, n - 245, 5) if Tm[i] - Tm[i - 240] <= 260 and Tm[i + 240] - Tm[i] <= 260])
def first(i, sg):
    e = Cv[i]
    for j in range(i + 1, i + 241):
        if sg == 1:
            if Lv[j] <= e - .10: return 0
            if Hv[j] >= e + .10: return 1
        else:
            if Hv[j] >= e + .10: return 0
            if Lv[j] <= e - .10: return 1
    return 0
yu = np.array([first(i, 1) for i in idx]); yd = np.array([first(i, -1) for i in idx])
X = F.iloc[idx].reset_index(drop=True); tt = T.iloc[idx].reset_index(drop=True)
per = pd.cut(tt, pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"]).astype(str).values
print(len(X), "点", X.shape[1], "特徴 | 上が先", yu.mean().round(3), "下が先", yd.mean().round(3))
out = []
for side, y in (("buy", yu), ("sell", yd)):
    for tr, te in ((["P1"], "P2"), (["P1", "P2"], "P3"), (["P1", "P2", "P3"], "P4")):
        a = np.isin(per, tr); b = per == te
        gb = HistGradientBoostingClassifier(max_iter=200, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=200, l2_regularization=1.0, random_state=0).fit(X[a], y[a])
        p = gb.predict_proba(X[b])[:, 1]; yy = y[b]; s = f"{side} {'+'.join(tr)}→{te} 全体{yy.mean():.1%}"
        for q in (.10, .05, .02, .01):
            k = p >= np.quantile(p, 1 - q); s += f" | 上位{q:.0%} {int(k.sum())}点 勝{yy[k].mean():.1%} {(yy[k] * 20 - 10.5).sum():+.0f}"
        print(s); out.append(pd.DataFrame(dict(time=tt[b].values, side=side, p=p, y=yy, per=te, i=idx[b])))
        if te == "P4":
            pi = permutation_importance(gb, X[b].iloc[::5], yy[::5], n_repeats=3, random_state=0, scoring="roc_auc")
            print("  効いた特徴:", ", ".join(f"{c} {v:.4f}" for c, v in sorted(zip(X.columns, pi.importances_mean), key=lambda z: -z[1])[:12]))
pd.concat(out).to_csv(R + "research_pdca/v8_timing116/tables/learn_scores.csv", index=False)
