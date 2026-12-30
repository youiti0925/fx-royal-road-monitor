"""実験。観測専用 / READY通知不可 / 売買未使用。第 8 回の直し(P09・P10・P02)を作り物の値段で確かめる。python -B test_r8.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8                                                                    # noqa: E402
from signals import indicators, np, pd                                       # noqa: E402


def series(c, sg, low=None):
    """買いの形で作った値段。sg=-1 は上下を反転(売り)。low={足: 下ひげの先}。-> (b, x)"""
    c = np.asarray(c, float)
    lo = c.copy()
    for i, v in (low or {}).items():
        lo[i] = v
    p = lambda v: 100 + sg * (v - 100)                                       # noqa: E731
    b = pd.DataFrame(dict(o=p(c), h=np.maximum(p(c), p(lo)), l=np.minimum(p(c), p(lo)), c=p(c)))
    return b, indicators(b)


noise = [100 + .02 * (-1) ** i for i in range(130)]
rise = [100 + .1 * (i + 1) for i in range(15)]                               # 広がりながら上げる
results = []


def check(name, got, want):
    results.append(got == want)
    print("ok " if got == want else "NG ", name, got)


for sg, side in ((1, "買い"), (-1, "売り")):
    for name, hold, want in (("P09 縮まない(上げてすぐ急落)", 0, True), ("P09 拡散の後に縮む", 12, False)):
        c = noise + rise + [101.5 + .005 * (-1) ** i for i in range(hold)] + [99.8]
        b, x = series(c, sg)
        ok, before, ratio, _ = r8.p09(b, x, sg, len(c) - 1)
        check(f"{side} {name}: 幅の比 {ratio:.2f}、第 7 回の決め方では ○={before}", (ok, before), (want, True))
    c = noise + [99.6]
    b, x = series(c, sg)
    ok, move, _ = r8.p10(b, x, sg, len(c) - 1)
    check(f"{side} P10 1 本で大きく動く: {move:.1f}σ", ok, True)
    c = noise + [100 - .02 * (i + 1) for i in range(30)]
    b, x = series(c, sg, low={len(c) - 1: 98.0})                            # -3σ には下ひげで届くが終値はゆっくり
    ok, move, _ = r8.p10(b, x, sg, len(c) - 1)
    check(f"{side} P10 ゆっくり: {move:.1f}σ", (ok, bool(x["sma"][-1])), (False, True))
    b, x = series(noise, sg)
    check(f"{side} P02 横ばい", r8.p02_range(x, len(noise) - 1), True)
    c = 100 + .02 * np.cumsum(np.random.RandomState(0).standard_normal(2000))        # 作り物の乱れた値動き
    b, x = series(c, sg)
    k = next(k for k in range(130, len(c)) if abs(x["slope"][k]) <= .1 and np.ptp(x["sma"][k - 20:k + 1]) > .4 * x["sd"][k])
    check(f"{side} P02 両端の差 {x['slope'][k]:+.2f} でも中心線が上下した所は横ばいでない", r8.p02_range(x, k), False)
print(f"pass {sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
