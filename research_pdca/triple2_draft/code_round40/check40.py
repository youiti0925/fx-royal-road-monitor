"""早く数えるための写しが、big_wave のもとの関数と同じ答えかを確かめる。 python check40.py -> check_same.csv"""
import lib40 as B
from lib40 import L, np, pd
import candles as C
import gen40 as N

K = N.Kit("USDJPY")
rng = np.random.default_rng(40)
bad = n = 0
for s in (1, -1):
    d, f = K.book.side[s]["E"], K.flag[s]
    for i in rng.integers(200, len(d), 1500):
        got = C.kinds(d, int(i)) & {"pin", "engulf", "big_up"}
        bad += got != {k for k in ("pin", "engulf", "big_up") if f[k][i]} or C.confirm_candle(d, int(i)) != bool(f["conf"][i])
        n += 1
out = [dict(何="反転の足・確認の足", 試した数=n, 違い=int(bad))]
bad = n = 0
for s in (1, -1):
    h4 = K.book.side[s]["H4"]
    for m in rng.integers(300, len(h4), 250):
        want = sorted((round(z["lo"], 6), round(z["hi"], 6), z["a"], z["b"], z["m"], z["r"]) for z in L.flip_lines(h4.iloc[:m]))
        got = sorted((round(z["lo"], 6), round(z["hi"], 6), z["a"], z["b"], z["m"], z["r"]) for z in K.hlines(s, int(m)) if z["r"] >= 0)
        bad += want != got
        n += 1
out.append(dict(何="昔の線(突破と床の役目まで)", 試した数=n, 違い=int(bad)))
d = pd.DataFrame(out)
d.to_csv(B.OUT / "check_same.csv", index=False, encoding="utf-8-sig")
print(d.to_string())
