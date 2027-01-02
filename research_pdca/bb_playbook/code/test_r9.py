"""実験。観測専用 / READY通知不可 / 売買未使用。第 9 回(60 分足の向き・戦術③の順番)を作り物の値段で確かめる。python -B test_r9.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r9                                                                    # noqa: E402
from signals import indicators, detect_side, np, pd                          # noqa: E402

results = []


def check(name, got, want):
    results.append(got == want)
    print("ok " if got == want else "NG ", name, got)


def series(c, sg):
    """買いの形で作った値段。sg=-1 は上下を反転(売り)。"""
    p = 100 + sg * (np.asarray(c, float) - 100)
    b = pd.DataFrame(dict(o=p, h=p, l=p, c=p))
    return b, indicators(b)


down = [110 - .1 * i for i in range(200)]                                    # 下げ続ける(中心線より下、5EMA も下)
end = down[-1]
for sg, side in ((1, "買い"), (-1, "売り")):
    # 60 分足が曲がった時:長く上げて、直近 6 本だけ下げる(売りは逆)
    up = [100 + .1 * i for i in range(140)]
    c = up + [up[-1] - 1.0 * (i + 1) for i in range(6)]
    b, y = series(c, sg)
    j = len(c) - 1
    v, d = r9.h1_move(y, j)
    old = y["slope"][j]
    check(f"{side} 60分足が曲がった:前の見方 {old:+.2f} はまだ元の向き、直近5本 {v:+.2f} は逆向き", (bool(sg * old > .1), d), (True, "down" if sg > 0 else "up"))
    # ③:足が先に中心線を抜け、5EMA が後で抜ける
    c = down + [end + 1.3] * 6
    b, x = series(c, sg)
    got = [r for r in detect_side(b, x, sg) if r["tactic"] == "T3" and r["k"] >= 200]
    check(f"{side} ③ 足が先・5EMA が後: (抜けた足, 合図の足)", [(r["cross_i"], r["k"]) for r in got][:1], [(200, 202)])
    # ③:足が抜けた後、5EMA が抜ける前に中心線の向こうへ戻る → 取り消し
    c = down + [end + 1.3] + [end - .1 * (i + 1) for i in range(8)]
    b, x = series(c, sg)
    got = [r for r in detect_side(b, x, sg) if r["tactic"] == "T3" and r["k"] >= 200]
    check(f"{side} ③ 途中で戻ったら取り消し: 合図の数", len(got), 0)
print(f"pass {sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
