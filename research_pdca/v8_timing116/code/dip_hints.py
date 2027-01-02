"""別ルートの実験。dip_halfyear.csv(半年分、線を使わない形 14,930 回)で、勝ちと負けの違いを色々な角度から見る。
分け目は前の 3 か月(9〜11 月)の 5 等分で決め、後ろの 3 か月(12〜2 月)に同じ分け目を当てる。王道の検証ではない。"""
import pandas as pd, numpy as np
o = pd.read_csv("/home/user/fx-royal-road-monitor/research_pdca/v8_timing116/tables/dip_halfyear.csv", parse_dates=["t"])
o["risk_per_drop"] = o.risk / o["drop"]; o["bounce_per_drop"] = o.bounce / o["drop"]
o["with240"] = o.mv240 * np.where(o.side == "買い", 1, 1)   # mv240 は入る向きで測ってある
A = o[o.t < "2022-12-01"]; B = o[o.t >= "2022-12-01"]
def S(g, T):
    w = (g[T] > 0).sum(); l = (g[T] < 0).sum(); return f"{len(g)}回 {w/max(w+l,1):.0%} 1回{g[T].mean():+.2f}"
print("全部  前:", S(A, "T5"), S(A, "T10"), S(A, "T20"), " 後:", S(B, "T5"), S(B, "T10"), S(B, "T20"))
for c in ["drop", "drop_min", "speed", "risk", "bounce", "turn_body", "mv240", "mv60_before", "rng240", "risk_per_drop", "new_low240", "hour"]:
    q = sorted(set(A[c].quantile([.2, .4, .6, .8]).round(2))) if c not in ("new_low240", "hour") else ([0.5] if c == "new_low240" else [3.5, 7.5, 11.5, 15.5, 19.5])
    bins = [-1e9] + q + [1e9]
    print(c)
    for lo, hi in zip(bins[:-1], bins[1:]):
        a = A[(A[c] > lo) & (A[c] <= hi)]; b = B[(B[c] > lo) & (B[c] <= hi)]
        print(f"  {lo:>8.1f}〜{hi:<8.1f} 前 利5 {S(a,'T5')} 利10 {S(a,'T10')} 利20 {S(a,'T20')} | 後 利5 {S(b,'T5')} 利10 {S(b,'T10')} 利20 {S(b,'T20')}")
