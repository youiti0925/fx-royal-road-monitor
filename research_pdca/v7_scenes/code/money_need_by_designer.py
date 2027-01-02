"""実験。観測専用 / 売買未使用。「1 年で元手 2 倍」に要る 1 回の平均と、その時に途中でどれだけ減るか(P27)。売買の結果は使わない。勝つと損切り幅の 3.3 倍、負けると 1 倍と置いた作り物のくじを 1 年ぶん 20,000 回引くだけ。"""
import numpy as np, csv
from pathlib import Path
B = 3.3; rng = np.random.default_rng(20270103); out = []
for n in (860, 310, 50):
    for f in (.01, .02):
        g = lambda p: n * (p * np.log(1 + f * B) + (1 - p) * np.log(1 - f)) - np.log(2)
        lo, hi = .2, .9
        for _ in range(60): lo, hi = ((lo + hi) / 2, hi) if g((lo + hi) / 2) < 0 else (lo, (lo + hi) / 2)
        p = hi; x = np.cumsum(np.where(rng.random((20000, n)) < p, np.log(1 + f * B), np.log(1 - f)), axis=1)
        x = np.c_[np.zeros(len(x)), x]; dd = 1 - np.exp((x - np.maximum.accumulate(x, axis=1)).min(axis=1))
        out.append({"1年の回数": n, "1回の賭け%": f * 100, "要る勝ちの割合%": round(p * 100, 1), "要る1回の平均(損切り幅の何倍)": round(p * B - (1 - p), 3), "途中の一番の減り まん中%": round(float(np.median(dd)) * 100), "途中の一番の減り 20年に1度%": round(float(np.percentile(dd, 95)) * 100), "1年後に元手より少ない割合%": round(float((x[:, -1] < 0).mean()) * 100)})
        print(out[-1])
P = Path(__file__).resolve().parents[1] / "tables/MONEY_NEED.csv"
with open(P, "w", encoding="utf-8", newline="") as h: w = csv.DictWriter(h, out[0]); w.writeheader(); w.writerows(out)
