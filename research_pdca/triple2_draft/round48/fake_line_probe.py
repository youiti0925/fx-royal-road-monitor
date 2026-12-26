"""作り物のでたらめな値動きだけ。本物の線には何の力も無い世界で、にせの線の入りが本物と同じ勝率になるかを見る。本物の値段は読まない。"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "small_wave/code"))
import numpy as np, arith
rg = np.random.default_rng(5)
n, step = 3000, 0.25                       # 1本の動き = ATR の 1/4
def result(c, i, stop=2.0, rr=3):
    y = c[i + 1:] - c[i]
    g, b = (y >= rr * stop), (y <= -stop)
    g = int(np.argmax(g)) if g.any() else 10**9; b = int(np.argmax(b)) if b.any() else 10**9
    return None if g == b else g < b
real, fake, early, miss = [], [], [], 0
for _ in range(6000):
    c = np.cumsum(rg.normal(0, step, n)); a = np.ones(n)
    e = None
    for t in range(80, 400):                                        # その時までの値だけで底と首を決める
        w = c[t - 60:t]; low = t - 60 + int(np.argmin(w))
        if not 5 <= t - low <= 40 or low < 10: continue
        lv = c[low - 10:low].max()
        if not 1 <= lv - c[low] <= 4: continue
        if c[t] >= lv + .3 and not (c[low + 1:t] >= lv + .3).any(): e = t; break
    if e is None: continue
    r = result(c, e)
    i = arith.fake_line_entry(rg, dict(c=c, atr=a), "long", lv, low)
    if r is None: continue
    real.append(r)
    if i is None: miss += 1; continue
    q = result(c, i)
    if q is not None: fake.append(q); early.append(i < e)
fake, early = np.array(fake), np.array(early)
se = lambda x: 100 * np.sqrt(np.mean(x) * (1 - np.mean(x)) / len(x))
print(f"本物 {len(real)}回 {100*np.mean(real):.1f}% ±{2*se(real):.1f} / にせ {len(fake)}回 {100*fake.mean():.1f}% ±{2*se(fake):.1f} (無し {miss})")
print(f"  にせのうち、本物より前に入った {100*early.mean():.0f}%: {100*fake[early].mean():.1f}% ±{2*se(fake[early]):.1f} / 後か同時: {100*fake[~early].mean():.1f}% ±{2*se(fake[~early]):.1f}")
